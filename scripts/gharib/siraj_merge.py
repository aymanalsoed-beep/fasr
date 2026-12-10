import json,glob,os,re,sys
sys.path.insert(0,'/home/claude/fasr/scripts/gharib')
from common import W,NAYAT,norm
from align import align2
from build import content
G='/home/claude/fasr/content/gharib/'
def wk(i): return tuple(map(int,i.split(':')))
recs=[]
for ln in open('/home/claude/fasr/scripts/gharib/siraj.tsv',encoding='utf-8'):
    pg,s,a,lem,gl=ln.rstrip('\n').split('|',4)
    recs.append(dict(pg=int(pg),s=int(s),a=int(a),lemma=lem,text=re.sub(r'\s+',' ',gl).strip()))
files={f:json.load(open(f,encoding='utf-8')) for f in sorted(glob.glob(G+'*.json'))}
def nk(t): return re.sub(r'[^ء-ي]','',norm(t))
idx={}; byroot={}
for f,L in files.items():
    for e in L:
        for w in e.get('locations',[]): idx.setdefault(w,[]).append(e)
        if e.get('ishtiqaq') and e.get('root'): byroot.setdefault(e['root'],e['ishtiqaq'])
def nq(r,e,ids):
    d={'book':'khudayri_siraj','loc':f"ص{r['pg']}",'text':r['text'],'voice':'own','verified':'auto'}
    if nk(r['lemma'])!=nk(e['lafz']): d['note']='تفسيرٌ لقوله: «'+' '.join(W[x]['t'] for x in ids)+'».'
    return d
att=new=fail=skip=0; newe={}
for r in recs:
    ids,a=align2(r['s'],r['a'],r['lemma'])
    if not ids: fail+=1; continue
    c=[i for i in ids if content(i)] or ids
    hit=[]
    for w in c:
        for e in idx.get(w,[]):
            if e not in hit: hit.append(e)
    if hit:
        for e in hit[:2]:
            if any(n.get('book')=='khudayri_siraj' for n in e['nuqul']): skip+=1; continue
            e['nuqul'].append(nq(r,e,ids)); att+=1
        continue
    if r['s']>98: fail+=1; continue
    s,a2,lo=wk(c[0]); kw=[x for x in c if wk(x)[:2]==(s,a2)]
    hi=wk(kw[-1])[2]
    locs=[f"{s}:{a2}:{k}" for k in range(lo,hi+1)] if hi-lo<=4 else kw
    e={'id':f"{s}-{a2}-{lo}",'lafz':' '.join(W[x]['t'] for x in locs),'root':W[kw[0]].get('root'),'locations':locs,'degree':0,'status':'draft','auto':True,'nuqul':[]}
    if e['id'] in newe: continue
    e['nuqul'].append(nq(r,e,ids))
    if e['root'] and e['root'] in byroot: e['ishtiqaq']=byroot[e['root']]
    newe[e['id']]=e
    for w in locs: idx.setdefault(w,[]).append(e)
    new+=1
print('attached',att,'skipped(already)',skip,'new',new,'fail',fail)
for e in newe.values():
    f=G+f"{int(e['id'].split('-')[0]):03d}.json"; files[f].append(e)
for f,L in files.items():
    if re.search(r'/\d{3}\.json$',f): L.sort(key=lambda e:wk(e['locations'][0].replace('…','0')) if e.get('locations') else (0,0,0))
    open(f,'w',encoding='utf-8').write(json.dumps(L,ensure_ascii=False,indent=1)+'\n')
