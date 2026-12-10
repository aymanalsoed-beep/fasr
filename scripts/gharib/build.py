import re, json, sys
from collections import defaultdict
from common import *
from parse import parse_IH, parse_IQ, parse_AU
from align import align2, SK, sk, ltoks
from books2 import parse_RG, parse_SM, parse_SJ, rootkey, WROOT, first_sentence
STOP=set('الله هو هي هم هن انت انتم نحن انا الذي الذين التي ما من ان لا قال قالوا كان كانوا يا ذلك هذا هذه تلك اولئك'.split())
def content(i):
    w=W[i]
    if w['pos']=='P' or not w.get('root'): return False
    if norm(w['plain']) in STOP or w.get('root')=='أ-ل-ه': return False
    return True
def poetry(txt):
    out=[]
    for m in re.finditer(r'(?:قال\s+([^:\n]{2,30}?)\s*:\s*)?\n?#?\s*([^\n.]{8,90}?\s\.\.\.\s[^\n]{4,90})',txt):
        v=clean(m.group(2)).strip(' .')
        v=re.sub(r'^[(\[]|[)\]]$','',v).strip()
        if '...' in v: out.append({'v':v,'n':(clean(m.group(1)) if m.group(1) else 'غير منسوب')})
    return out[:3]
def trim(t,n=360):
    t=t.strip(' :،')
    t=t.split(' ... ')[0] if ' ... ' in t else t
    # drop trailing 'قال الشاعر' style lead-in for a verse
    t=re.sub(r'(،|\.)?\s*(قال|وقال|ومنه قول|كقول|قال الشاعر)[^.]{0,40}:?\s*$','',t)
    t=re.sub(r'[،,]?\s*(ويؤيده|ويدل عليه|كقوله|ومنه|نحو|وقوله|ومثله)\s*(قوله)?(\s*تعالى)?\s*:?\s*$','',t)
    if len(t)<=n: return t.strip()
    c=t[:n]; i=max(c.rfind('.'),c.rfind('؛'))
    if i>60: return c[:i+1]
    i=c.rfind('،')
    if i>60: return c[:i]
    return c[:c.rfind(' ')]
def seq_recs():
    out=[]
    for f in (parse_AU,parse_IQ,parse_IH):
        for r in f():
            B=r['B']; raw=r['raw']; base=r['off']
            ge=r.get('gloss_end', base+len(raw))
            seg=B.t[r['gloss_off']:ge]
            txt=trim(clean(seg),260 if r['book']=='samin_umda' else 360)
            if len(re.sub(r'\W','',txt))<2: continue
            ex=''.join(x[1]+'\n' for x in r['extra'][:3])
            sh=poetry(B.t[r['gloss_off']:ge]+'\n'+ex) if r['book']!='ibn_haim_tibyan' or True else []
            out.append(dict(book=r['book'],s=r['s'],a=r['a'],lemma=r['lemma'],text=txt,loc=B.loc(r['gloss_off'],r['gloss_off']+max(1,len(seg[:len(txt)+20]))),shahid=sh))
    return out
def yazidi_recs(path=__import__('os').path.join(__import__('os').path.dirname(__file__),'yazidi.tsv')):
    out=[]
    for ln in open(path,encoding='utf-8'):
        ln=ln.rstrip('\n')
        if not ln: continue
        pg,s,a,lem,gl=ln.split('|',4)
        gl=re.sub(r'\s+',' ',gl).strip(' :')
        out.append(dict(book='yazidi_gharib',s=int(s),a=int(a),lemma=lem,text=trim(gl,360),loc=f'ص{pg}',shahid=[]))
    return out
def main():
    recs=seq_recs()+yazidi_recs()
    secs,rg=parse_RG(); sm=parse_SM(); sj=parse_SJ()
    for r in sm: r['text']=trim(r['text'],260)
    for r in rg:
        r['text']=re.split(r'،?\s*(?:وقوله|وقال|نحو|وعلى هذا|ومنه)\b',r['text'])[0].strip(' ،')
    items=[]  # (book, ids, rec)
    miss=defaultdict(int)
    for r in recs:
        ids,a=align2(r['s'],r['a'],r['lemma'])
        if not ids: miss[r['book']]+=1; continue
        r['a']=a; items.append((r,ids))
    for r in rg+sm:
        if r['s'] is None: continue
        ids,a=align2(r['s'],r['a'],r['lemma'])
        if not ids: miss[r['book']]+=1; continue
        ids=[i for i in ids if WROOT.get(i)==r['rootk']]
        if not ids or len(r['text'])<5: miss[r['book']]+=1; continue
        r['a']=a; items.append((r,ids))
    # SJ: global occurrences in reading order
    order=list(AY.keys())
    sj_by_sec=defaultdict(list)
    for r in sj: sj_by_sec[r['sec']].append(r)
    for sec,lst in sj_by_sec.items():
        last=-1
        for r in sorted(lst,key=lambda x:x['order']):
            lt=ltoks(r['lemma'])
            L=''.join(sk(t) for t in lt)
            if len(L)<3: miss['sj']+=1; continue
            hint=None
            if r['sura_hint']:
                from books2 import sura_by_name
                hint=sura_by_name(r['sura_hint'])
            hits=[]
            for idx,k in enumerate(order):
                S,mp=SK[k]; i=S.find(L)
                if i>=0:
                    if hint and AY[k]['s']!=hint: continue
                    ids=[]
                    for w in mp[i:i+len(L)]:
                        if w not in ids: ids.append(w)
                    hits.append((idx,k,ids))
            if not hits: miss['sj']+=1; continue
            pick=next((h for h in hits if h[0]>=last),hits[0])
            last=pick[0]
            rr=dict(book='sijistani_nuzha',s=AY[pick[1]]['s'],a=AY[pick[1]]['a'],lemma=r['lemma'],text=r['text'],loc=r['loc'],shahid=[])
            items.append((rr,pick[2]))
    print('aligned',len(items),'miss',dict(miss),file=sys.stderr)
    # cluster
    parent={}
    def f(x):
        while parent.setdefault(x,x)!=x:
            parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def u(a,b): parent[f(a)]=f(b)
    keyed=[]
    for r,ids in items:
        c=[i for i in ids if content(i)]
        if not c: continue
        keyed.append((r,ids,c))
        if len(c)<=3:
            for x in c[1:]: u(c[0],x)
            f(c[0])
    clusters=defaultdict(list)
    for r,ids,c in keyed:
        if len(c)<=3: clusters[f(c[0])].append((r,ids,c))
    # long spans: attach to clusters they overlap, else own cluster
    for r,ids,c in keyed:
        if len(c)>3:
            roots={f(x) for x in c if x in parent}
            if roots:
                for ro in roots: clusters[ro].append((r,ids,c))
            else:
                for x in c[1:]: u(c[0],x)
                clusters[f(c[0])].append((r,ids,c))
    return clusters,secs
CORE=['abu_ubayda_majaz','yazidi_gharib','ibn_qutayba_gharib','sijistani_nuzha','raghib_mufradat','samin_umda','ibn_haim_tibyan']
DEATH={'abu_ubayda_majaz':209,'yazidi_gharib':237,'ibn_qutayba_gharib':276,'sijistani_nuzha':330,'raghib_mufradat':502,'samin_umda':756,'ibn_haim_tibyan':815}
def wid_key(i): return tuple(map(int,i.split(':')))
def emit(clusters,secs):
    bys=defaultdict(list)
    for root,mem in clusters.items():
        # key words: content words glossed by most records
        cnt=defaultdict(int)
        for r,ids,c in mem:
            for x in set(c): cnt[x]+=1
        best=max(cnt.values())
        key=sorted([x for x,v in cnt.items() if v==best],key=wid_key)
        # locations: contiguous span covering key words within one ayah (first key word's ayah)
        s,a,_=wid_key(key[0])
        kw=[x for x in key if wid_key(x)[:2]==(s,a)]
        lo,hi=wid_key(kw[0])[2],wid_key(kw[-1])[2]
        locs=[f"{s}:{a}:{k}" for k in range(lo,hi+1)]
        if hi-lo>4: locs=kw
        lafz=' '.join(W[x]['t'] for x in locs)
        nuq=[];seen=set()
        for r,ids,c in sorted(mem,key=lambda x:DEATH.get(x[0]['book'],999)):
            k=(r['book'],r['text'])
            if k in seen: continue
            seen.add(k)
            d={'book':r['book'],'loc':r['loc'],'text':r['text'],'voice':'own','verified':'auto'}
            if len(c)>3 or wid_key(ids[0])[:2]!=(s,a) or not set(c)&set(kw):
                d['note']='تفسيرٌ لقوله: «'+' '.join(W[x]['t'] for x in ids)+'».'
            if r.get('shahid'): d['shahid']=r['shahid']
            nuq.append(d)
        books={n['book'] for n in nuq}
        deg=len(books & set(CORE))
        rootw=W[kw[0]].get('root')
        e={'id':f"{s}-{a}-{lo}",'lafz':lafz,'root':rootw,'locations':locs,'degree':deg,'status':'draft','auto':True,'nuqul':nuq}
        rk=rootkey(rootw) if rootw else None
        if rk and rk in secs and secs[rk]['text']:
            e['ishtiqaq']=[{'book':'raghib_mufradat','loc':secs[rk]['loc'],'text':secs[rk]['text'],'voice':'own','verified':'auto'}]
        bys[s].append(e)
    return bys
if __name__=='__main__':
    cl,secs=main(); bys=emit(cl,secs)
    import pickle; pickle.dump(bys,open('/home/claude/gen/bys.pkl','wb'))
    tot=sum(len(v) for v in bys.values()); print('entries',tot)
    from collections import Counter
    print(Counter(e['degree'] for v in bys.values() for e in v))
