import re
from common import *
from parse import sura_headers, NAME2N, ALIAS
HZ=str.maketrans({'أ':'ء','إ':'ء','ؤ':'ء','ئ':'ء','آ':'ء','ا':'ا'})
def rootkey(r):
    r=re.sub(r'[\s\-:]','',r).translate(HZ)
    return r
WROOT={}
for k,v in W.items():
    if v.get('root'): WROOT[k]=rootkey(v['root'])
def sura_by_name(nm):
    n=norm(nm).replace(' ','').replace('سوره','')
    n=re.sub(r'[^ء-ي]','',n)
    if n in NAME2N: return NAME2N[n]
    if n in ALIAS: return ALIAS[n]
    for k,v in NAME2N.items():
        if len(k)>2 and (n.startswith(k) or k.startswith(n)) and len(n)>2: return v
    return None
def first_sentence(t,maxlen=260):
    m=re.search(r'^(.{6,%d}?[.؛])(\s|$)'%maxlen,t)
    if m and len(m.group(1))<=120: return m.group(1)
    m2=re.search(r'^(.{25,160}?)،',t)
    if m2: return m2.group(1)
    if m: return m.group(1)
    if len(t)<=maxlen: return t
    cut=t[:maxlen]; i=max(cut.rfind('،'),cut.rfind(','))
    return cut[:i] if i>40 else cut
def parse_RG():
    b=Book('/home/claude/src/RG.txt',False); t=b.t
    heads=[(m.start(),m.end(),m.group(1).strip()) for m in re.finditer(r'(?m)^### \| ([ء-ي]{2,5})\s*$',t)]
    secs={}; recs=[]
    for i,(off,hend,root) in enumerate(heads):
        end=heads[i+1][0] if i+1<len(heads) else len(t)
        body_off=hend+1
        raw=t[body_off:end]; c=clean(raw.lstrip('# '))
        rk=rootkey(root)
        if rk not in secs:
            # ishtiqaq: first sentence and its location
            fs=first_sentence(c)
            if not c.startswith('ال') and not any(ch in c[:12] for ch in root[:2]): fs=None
            secs[rk]=dict(text=fs,loc=b.loc(body_off,body_off+20),root=root)
        for m in re.finditer(r'\[([^\]/\[]{2,20})/\s*([\d\s\-،]+)\]',raw):
            s=sura_by_name(m.group(1));
            if not s: continue
            try: a=int(re.findall(r'\d+',m.group(2))[0])
            except: continue
            after=raw[m.end():m.end()+400]
            ma=re.match(r'\s*[،,]?\s*(?:~~)?\s*(أي:?\s*[^\[]{3,300}?)(?:[.؛]|(?=\[)|$)',after.replace('\n~~',' '))
            if not ma: continue
            before=raw[max(0,m.start()-160):m.start()].replace('\n~~',' ')
            frag=re.split(r'(?:تعالى|وجل|قال|وقوله|وقال|نحو)\s*:?|[:،.]\s',before)[-1].strip()
            gl=clean(ma.group(1))
            recs.append(dict(book='raghib_mufradat',s=s,a=a,lemma=clean(frag.lstrip('# ')),rootk=rk,text=gl,loc=b.loc(body_off+m.end(),body_off+m.end()+20)))
    return secs,recs
def parse_SM():
    b=Book('/home/claude/src/SM.txt',True); t=b.t
    heads=[(m.start(),m.end(),m.group(1)) for m in re.finditer(r'(?m)^#+\s*\|*\s*([ء-ي](?: [ء-ي]){1,3})\s*:\s*$',t)]
    recs=[]
    for i,(off,hend,root) in enumerate(heads):
        end=heads[i+1][0] if i+1<len(heads) else len(t)
        raw=t[hend:end]; rk=rootkey(root)
        flat=raw.replace('\n~~',' ').replace('\n# ',' ')
        for m in re.finditer(r'\{([^}]{2,200})\}\s*\[([^\]:\[]{2,20}):\s*([\d\s\-،و]+)\]\s*',flat):
            s=sura_by_name(m.group(2))
            if not s: continue
            a=int(re.findall(r'\d+',m.group(3))[0])
            nxt=flat[m.end():m.end()+500]
            nxt=re.split(r'\{|قوله تعالى|وقوله',nxt)[0]
            if not re.match(r'\s*(أي|يعني|معناه)',nxt): continue
            gl=clean(first_sentence(clean(nxt),300))
            if len(gl)<6: continue
            # locate in original text for page
            key=gl[:15]
            recs.append(dict(book='samin_umda',s=s,a=a,lemma=clean(m.group(1)),rootk=rk,text=gl,off_hint=(hend,end,key)))
    # page: find the gloss start in raw region
    for r in recs:
        hend,end,key=r.pop('off_hint')
        reg=b.t[hend:end]; 
        fl=re.sub(r'\s+',' ',PAGE.sub(' ',reg))
        j=reg.find(key.split(' ')[0]+' '+(key.split(' ')[1] if len(key.split(' '))>1 else ''))
        r['loc']=b.loc(hend+max(j,0),hend+max(j,0)+5)
    return recs
def parse_SJ():
    b=Book('/home/claude/src/SJ.txt',False); t=b.t
    start=t.find('(باب الهمزة)'); 
    if start<0: start=0
    secs=[m.start() for m in re.finditer(r'(?m)^### \|',t) if m.start()>=start]+[len(t)]
    recs=[]
    for i in range(len(secs)-1):
        off=secs[i]; end=secs[i+1]
        reg=t[off:end]
        # flatten keeping offsets roughly: work on reg, find entries "lemma: gloss" boundaries
        nl=reg.find('\n'); body=reg[nl+1:].replace('\n~~','   ').replace('\n# ','   ').replace('\n',' ')
        bo=off+nl+1
        for m in re.finditer(r'(?:^#\s*|(?<=[.\]])\s+)(?:\[)?([ء-ي\s\[\]\(\){}]{2,45}?)\s*(?:\[[^\]]{2,25}\]\s*)?:\s',body,re.M):
            lem=m.group(1)
            if re.search(r'(قال|يقال|وقيل|قيل|ويقال|أي|يعني|وقوله|كقوله|ومنه|وهو|وهي|الشاعر|تعالى)$',lem.strip()) or len(lem.split())>5: continue
            st=m.start(1)
            nxt=re.search(r'(?<=[.\]])\s+(?:\[)?[ء-ي\s\(\)]{2,45}?\s*(?:\[[^\]]{2,25}\]\s*)?:\s',body[m.end():])
            ge=m.end()+(nxt.start() if nxt else len(body)-m.end())
            ge=min(ge,m.end()+500)
            full=body[st:ge]
            brk=re.search(r'\[([^\]]{2,25})\]',body[m.start():m.end()])
            tx=clean(full.replace('# ',''))
            if tx and tx.split(':')[0].endswith(']') and '[' not in tx.split(':')[0]: tx='['+tx
            tx=first_sentence(tx,320) if len(tx)>320 else tx
            recs.append(dict(book='sijistani_nuzha',lemma=clean(lem.strip('[]{}() ')),sura_hint=brk.group(1) if brk else None,text=tx,loc=b.loc(bo+st,bo+st+10),order=bo+st,sec=i))
    return recs
if __name__=='__main__':
    secs,rg=parse_RG(); print('RG roots',len(secs),'ayah glosses',len(rg)); print(rg[:3]); print(list(secs.items())[:3])
    sm=parse_SM(); print('SM',len(sm)); print(sm[:3])
    sj=parse_SJ(); print('SJ',len(sj)); import random; random.seed(3); print(random.sample(sj,5))
