import re
from common import *
TOK={}
for k,v in AY.items():
    TOK[k]=[(w,norm(W[w]['plain'])) for w in v['words']]
def core(x):
    x=norm(x)
    x=re.sub(r'^[وف](?=..)','',x)
    return x
def eq(a,b):
    if a==b: return True
    ca,cb=core(a),core(b)
    if ca==cb: return True
    for p in ('ال','بال','وال','فال','لل','ب','ل','ك'):
        if cb.startswith(p) and cb[len(p):]==ca: return True
        if ca.startswith(p) and ca[len(p):]==cb: return True
    # ta marbuta/alif variants already normalized; allow alif dropping (رحمن)
    if ca.replace('ا','')==cb.replace('ا','') and len(ca)>3: return True
    return False
def find(toks, lt):
    n=len(lt)
    for i in range(len(toks)-n+1):
        if all(eq(lt[j],toks[i+j][1]) for j in range(n)): return [toks[i+j][0] for j in range(n)]
    return None
def ltoks(lemma):
    l=re.sub(r'[^ء-ي\s]',' ',norm(lemma))
    return [x for x in l.split() if x]
def align(s,a,lemma):
    lt=ltoks(lemma)
    if not lt: return None,None
    order=[a]+[x for d in (1,-1,2,-2,3,-3) for x in [a+d]]
    for tries in (lt, lt[:3], lt[:2], lt[:1]):
        for x in order:
            k=f"{s}:{x}"
            if k in TOK:
                r=find(TOK[k],tries)
                if r: return r,x
        if len(tries)==1: break
    for x in range(1,NAYAT[s]+1):
        r=find(TOK[f"{s}:{x}"],lt)
        if r: return r,x
    return None,None
def sk(tok):
    t=norm(tok).replace(' ','')
    t=re.sub(r'^(و|ف)(?=...)','',t)
    t=re.sub(r'^(بال|كال|لل|ال)(?=..)','',t)
    t=t.replace('ا','').replace('ي','ى').replace('ى','')  # drop long vowels alif/ya for spelling variance
    return t
SK={}
for k,v in TOK.items():
    s='';mp=[]
    for w,t in v:
        x=sk(t); s+=x; mp+= [w]*len(x)
    SK[k]=(s,mp)
def align2(s,a,lemma):
    ids,x=align(s,a,lemma)
    if ids: return ids,x
    lt=ltoks(lemma)
    if not lt: return None,None
    for tries in (lt, lt[:3], lt[:2]):
        L=''.join(sk(t) for t in tries)
        if len(L)<3: continue
        for x in [a]+[a+d for d in (1,-1,2,-2,3,-3)]+list(range(1,NAYAT[s]+1)):
            k=f"{s}:{x}"
            if k not in SK: continue
            S,mp=SK[k]; i=S.find(L)
            if i>=0:
                ids=[]
                for w in mp[i:i+len(L)]:
                    if w not in ids: ids.append(w)
                return ids,x
    return None,None
