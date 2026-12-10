import re, json, bisect
Q=json.load(open('/home/claude/fasr/src/data/quran.json'))
SNAME={s['n']:s['name'] for s in Q['surahs']}
NAYAT={s['n']:s['ayat'] for s in Q['surahs']}
W=Q['words']; AY=Q['ayat']
def norm(s):
    s=re.sub(r'[ً-ٰٟۖ-ۭـ]','',s)
    for a,b in (('ٱ','ا'),('أ','ا'),('إ','ا'),('آ','ا'),('ى','ي'),('ة','ه'),('ؤ','و'),('ئ','ي'),('ء','')):
        s=s.replace(a,b)
    return s
PAGE=re.compile(r'\s*PageV(\d+)P(\d+)\s*')
class Book:
    def __init__(self,path,multi):
        self.t=open(path,encoding='utf8').read()
        self.marks=[(m.start(),int(m.group(1)),int(m.group(2))) for m in PAGE.finditer(self.t)]
        self.pos=[m[0] for m in self.marks]; self.multi=multi
    def page(self,off):
        i=bisect.bisect_left(self.pos,off)
        if i>=len(self.marks): i=len(self.marks)-1
        return self.marks[i][1:]
    def loc(self,a,b):
        v1,p1=self.page(a); v2,p2=self.page(max(a,b-1))
        f=lambda v,p:(f"ج{v}/ص{p}" if self.multi else f"ص{p}")
        if (v1,p1)==(v2,p2): return f(v1,p1)
        if v1==v2: return f(v1,p1)+f"–{p2}"
        return f(v1,p1)+"–"+f(v2,p2)
def clean(t):
    t=PAGE.sub(' ',t)
    t=re.sub(r'\bms\d+\b','',t)
    t=re.sub(r'\n~~',' ',t); t=re.sub(r'\n#\s*',' ',t); t=t.replace('~~',' ')
    t=re.sub(r'(^|\s)#+\s',' ',t)
    t=re.sub(r'«\s*\d+\s*»','',t)
    t=re.sub(r'\(\s*\d+\s*\)','',t)
    t=re.sub(r'\[\s*\d{3,4}\s*\]','',t)   # AU poem numbers [294]
    t=re.sub(r'\s+',' ',t).strip()
    t=re.sub(r'\s+([.،,:؛])',r'\1',t)
    return t
