import re
from common import *
NAME2N={norm(v).replace(' ',''):k for k,v in SNAME.items()}
ALIAS={'الحمد':1,'بنياسراييل':17,'المومن':40,'حمالسجده':41,'عسق':42,'القتال':47,'محمد':47,'ن':68,'القلم':68,'سالسايل':70,'الدهر':76,'هلاتي':76,'عميتسايلون':78,'الاعمي':80,'البريه':98,'لميكن':98,'البينه':98,'الانشراح':94,'المنشرح':94,'اللهب':111,'ابيلهب':111,'تبت':111,'الملايكه':35,'التطفيف':83,'المطففين':83}
HEADPAT=re.compile(r'(?m)^(?:### [|$] (?:\d+-? )?|# )«?سورة[^\n]{0,45}$')
def sura_headers(t):
    out=[];prev=0
    for m in HEADPAT.finditer(t):
        h=m.group(0)
        num=re.search(r'^### \$ (\d+)-|^### \| (\d+) |\((\d+)\)',h)
        n=None
        if num:
            n=int([g for g in num.groups() if g][0])
            if not (prev<n<=prev+3): n=None
        if n is None:
            nm=norm(re.sub(r'[«»\[\]()\d#|$\-]','',h)).replace('سوره','',1).replace(' ','')
            nm=re.sub(r'(عليه|عليها|عليهم|صلوات).*','',nm)
            for k,v in list(ALIAS.items())+list(NAME2N.items()):
                if prev<v<=prev+3 and (nm==k or nm.startswith(k) and len(k)>2): n=v;break
        if n is None: n=prev+1
        out.append((m.start(),n)); prev=n
    return out
def paras(text, start, end):
    """split region into paragraphs; each starts with '# ' or '### '. return list of (off, raw)"""
    out=[]; 
    for m in re.finditer(r'(?m)^(#{1,3}\s?[|$]?.*(?:\n~~.*)*)', text[start:end]):
        out.append((start+m.start(), m.group(1)))
    return out
def parse_IH():
    b=Book('/home/claude/src/IH.txt',False); t=b.t; recs=[]
    heads=sura_headers(t)
    for i,(off,s) in enumerate(heads):
        end=heads[i+1][0] if i+1<len(heads) else t.find('فهرس',off) if s==114 else len(t)
        if end<0: end=len(t)
        for po,raw in paras(t,off,end):
            if raw.startswith('###'): continue
            body=raw[2:]
            m=re.match(r'(.+?)\s*\[([\d،,\s\-]+)\]\s*:?\s*(.*)',body,re.S)
            if not m or len(m.group(1))>80: 
                if recs and recs[-1]['s']==s: recs[-1]['extra'].append((po,raw))
                continue
            ay=int(re.findall(r'\d+',m.group(2))[0])
            recs.append(dict(book='ibn_haim_tibyan',s=s,a=ay,lemma=clean(m.group(1)),gloss_off=po+2+m.start(3),off=po,raw=raw,extra=[],B=b))
    return recs
def parse_IQ():
    b=Book('/home/claude/src/IQ.txt',False); t=b.t; recs=[]
    heads=sura_headers(t)
    for i,(off,s) in enumerate(heads):
        end=heads[i+1][0] if i+1<len(heads) else len(t)
        ay=None
        for po,raw in paras(t,off,end):
            mh=re.match(r'### \| ([\d،,\s\-]+)-',raw)
            if mh: ay=int(re.findall(r'\d+',mh.group(1))[0]); continue
            if raw.startswith('###') or ay is None: continue
            body=raw[2:]
            m=re.search(r'\{([^}]+)\}|^\(([^)]+)\)',body)
            if not m or m.start()>40:
                if recs and recs[-1]['s']==s: recs[-1]['extra'].append((po,raw))
                continue
            recs.append(dict(book='ibn_qutayba_gharib',s=s,a=ay,lemma=clean(m.group(1) or m.group(2)),gloss_off=po+2+m.end(),off=po,raw=raw,extra=[],B=b))
    return recs
def parse_AU():
    b=Book('/home/claude/src/AU.txt',True); t=b.t; recs=[]
    heads=sura_headers(t)
    for i,(off,s) in enumerate(heads):
        end=heads[i+1][0] if i+1<len(heads) else len(t)
        for po,raw in paras(t,off,end):
            if raw.startswith('###'): continue
            body=raw[2:]
            ms=list(re.finditer(r'«([^»]{1,120})»\s*\((\d+)\)',body))
            if not ms:
                if recs and recs[-1]['s']==s: recs[-1]['extra'].append((po,raw))
                continue
            for j,m in enumerate(ms):
                if m.group(1).startswith('سورة'): continue
                recs.append(dict(book='abu_ubayda_majaz',s=s,a=int(m.group(2)),lemma=clean(m.group(1)),gloss_off=po+2+m.end(),gloss_end=po+2+(ms[j+1].start() if j+1<len(ms) else len(body)),off=po,raw=raw,extra=[],B=b))
    return recs
if __name__=='__main__':
    from collections import Counter
    for f in (parse_IH,parse_IQ,parse_AU):
        r=f(); c=Counter(x['s'] for x in r)
        print(f.__name__,len(r),'suras',len(c),'missing',[n for n in range(1,115) if n not in c][:30])
