"""تقسيم نصوص المعاجم (OpenITI) إلى مواد، وربطها بجذور القرآن.
python3 parse.py <dir-of-txt> <out.pkl>
"""
import re, sys, json, bisect, pickle, collections
SRC = sys.argv[1] if len(sys.argv)>1 else ''
Q = json.load(open('/home/claude/fasr/src/data/quran.json'))
QROOTS = sorted({w['root'] for w in Q['words'].values() if w.get('root')})
AR = 'ء-ي'
def nk(s):
    s = re.sub(r'[ً-ْٰـ]', '', s)
    s = re.sub('[أإآؤئء]', 'ء', s).replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(f'[^{AR}]', '', s)
KEY = {}
for r in QROOTS: KEY.setdefault(nk(r), r)
def match(h):
    k = nk(h)
    if not 2 <= len(k) <= 5: return None
    cands = [k]
    if len(k) == 2: cands.append(k + k[1])
    for c in list(cands):
        if c[-1] in 'اي': cands += [c[:-1] + 'ي', c[:-1] + 'و']
        if len(c) == 3 and c[1] == 'ا': cands += [c[0] + 'و' + c[2], c[0] + 'ي' + c[2]]
        if c[0] == 'ا': cands += ['ء' + c[1:]]
    for c in cands:
        if c in KEY: return KEY[c]
    return None
PAGE = re.compile(r'PageV(\d+)P(\d+)')
def clean(t):
    t = PAGE.sub(' ', t)
    t = re.sub(r'\bms\d+\b', '', t)
    t = re.sub(r'«\s*\d+\s*»', '', t)
    t = re.sub(r'\(\s*\d{1,3}\s*\)', '', t)
    t = re.sub(r'[ \t]+', ' ', t).strip()
    return re.sub(r' ([.،,:؛])', r'\1', t)

def segments(name, multi, is_head):
    """is_head(line, state) -> heading str | '' (boundary w/o root) | None"""
    lines = open(f'{SRC}/{name}.txt', encoding='utf8').read().split('\n')
    # offsets for page lookup
    text = '\n'.join(lines); marks = [(m.start(), int(m.group(1)), int(m.group(2))) for m in PAGE.finditer(text)]
    pos = [m[0] for m in marks]
    def page(off):
        i = min(bisect.bisect_left(pos, off), len(marks) - 1); return marks[i][1:]
    def loc(a, b):
        (v1, p1), (v2, p2) = page(a), page(b)
        f = (lambda v, p: f'ج{v}/ص{p}') if multi else (lambda v, p: f'ص{p}')
        if (v1, p1) == (v2, p2): return f(v1, p1)
        if v1 == v2: return f(v1, p1) + f'–{p2}'
        return f(v1, p1) + '–' + f(v2, p2)
    out = collections.defaultdict(list); cur = None; state = {}
    off = 0
    def flush():
        if cur and cur[2]:
            paras = []
            for l in cur[2]:
                if l.startswith('~~') and paras: paras[-1] += ' ' + l[2:]
                else: paras.append(re.sub(r'^(###\s*[|$]+|#)\s*', '', l.lstrip('~')))
            paras = [p for p in (clean(p) for p in paras) if p and not re.fullmatch(r'[\d\s.\-]*', p)]
            if paras: out[cur[0]].append({'loc': loc(cur[1], cur[3]), 'paras': paras, 'head': cur[4]})
    for l in lines:
        h = is_head(re.sub(r'\s*\bms\d+\b', '', l).rstrip(), state)
        if h is not None:
            flush(); r = match(h) if h else None
            cur = [r, off, [], off, h] if r else None
        if cur is not None:
            if h is None or keep_head.get(name): cur[2].append(l)
            elif h is not None: cur[2].append(l)
            cur[3] = off + len(l)
        off += len(l) + 1
    flush()
    return out
keep_head = {}
LET = f'[{AR}]'
STOP = {'قال', 'اي', 'ءي', 'علي', 'ان', 'ءن', 'او', 'ءو', 'ما', 'لا', 'في', 'من', 'هو', 'هي', 'ثم', 'اذا', 'ءذا', 'قلت', 'يقال', 'قيل', 'الي', 'ءلي', 'كما', 'ذا', 'اذ', 'ءذ', 'لم', 'لن', 'قد', 'بل', 'نعم', 'كان', 'وقال', 'ويقال', 'اي', 'ءيضا', 'يعني', 'وهو', 'كذا', 'لو', 'هل', 'ان'}
def babfasl(l, s):
    m = re.match(rf'^###\s*\|+\s*(باب|فصل)\s+(ال{LET}+)', l)
    if m:
        s[m.group(1)] = LNAME.get(m.group(2)); return True
def ok_bf(w, s):
    w = nk(w); b, f = s.get('باب'), s.get('فصل')
    if not b or not f or len(w) < 2: return False
    last_ok = w[-1] == b or (b in 'ويء' and w[-1] in 'ويا') or (b == 'ء' and w[-1] in 'اء')
    return (w[0] == f or (f == 'ء' and w[0] in 'اء')) and last_ok
def h_lis(l, s):
    m = re.match(rf'^### \$+ ?\s*({LET}+)\s*:', l)
    if m: return m.group(1)
    if l.startswith('### |'):
        babfasl(l, s); return ''
    m = re.match(rf'^# ({LET}{{2,5}})\s*:', l)
    if m and not nk(m.group(1)).startswith('ال') and nk(m.group(1)) not in STOP and ok_bf(m.group(1), s): return m.group(1)
def h_sih(l, s):
    m = re.match(rf'^### \| \[({LET}+)\]', l)
    if m: return m.group(1)
    if l.startswith('###'): return ''
def h_maq(l, s):
    m = re.match(rf'^### \| \(({LET}+)\)', l)
    if m: return m.group(1)
    if l.startswith('###'): return ''
def h_rg(l, s):
    m = re.match(rf'^### \| ({LET}+)\s*$', l)
    if m: return m.group(1)
    if l.startswith('###'): return ''
def h_jam(l, s):
    m = re.match(rf'^# \[({LET}+)\]', l)
    if m: return m.group(1)
    if l.startswith('###'): return ''
def h_sm(l, s):
    m = re.match(rf'^#+ ?\|?\s*({LET}(?: ?ـ? ?{LET}){{1,4}})\s*:?\s*$', l)
    if m and ' ' in m.group(1): return m.group(1)
    if l.startswith('###'): return ''
def h_muh(l, s):
    if not l.startswith('###'): return None
    seqs = re.findall(rf'(?<![{AR}])({LET}(?: {LET}){{1,4}})(?![{AR}])', l)
    if seqs: return seqs[-1]
    names = [LNAME[n] for n in re.findall(rf'و?(ال{LET}+)', l) if n in LNAME]
    if 2 <= len(names) <= 4 and not re.search('حرف|باب|أبواب', l): return ''.join(names)
    return ''
def letters_hdr(l, s):
    # باب / spaced-letter headings set the allowed letters
    if l.startswith('###') or re.match(rf'^# \(?{LET}( {LET}){{1,4}}\)?\s*:?\s*$', l):
        ls = set(re.findall(rf'(?<!{LET}){LET}(?!{LET})', l))
        for nm in re.findall(rf'و?(ال{LET}+)', l):
            if nm in LNAME: ls.add(LNAME[nm])
        for w in re.findall(rf'({LET}{{3,4}})(?=\s*[،,])', l): ls |= set(nk(w))
        ls = {nk(x) for x in ls if nk(x)}
        if ls: s['L'] = ls
        return True
def h_perm(l, s):
    if letters_hdr(l, s): return ''
    m = re.match(rf'^# ({LET}{{2,5}})((?:\s*[،,]\s*{LET}{{2,5}})*)\s*:?\s*[(\[]?\s*(?:مستعمل|مهمل|أهمل|استعمل)', l)
    if m:
        s['L'] = set(nk(m.group(1))); return ''
    m = re.match(rf'^# \(?({LET}{{2,5}})\)?\s*:', l)
    if m:
        w = nk(m.group(1)); L = {nk(x) for x in s.get('L', set())} | set('اويء')
        if w.startswith('ال') or w in STOP: return None
        if set(w) <= L: return m.group(1)
def h_qam(l, s):
    if l.startswith('### |'):
        t = l[5:].strip()
        m = re.match(rf'باب ({LET}+)', t)
        if m: s['bab'] = m.group(1)
        m = re.match(rf'فصل ({LET}+)', t)
        if m: s['fasl'] = m.group(1)
        return ''
    m = re.match(rf'^# • ?(\S+)', l)
    if m and 'bab' in s and 'fasl' in s:
        return qam_root(m.group(1), s)
LNAME = {'الهمزة': 'ء', 'الألف': 'ء', 'الباء': 'ب', 'التاء': 'ت', 'الثاء': 'ث', 'الجيم': 'ج', 'الحاء': 'ح', 'الخاء': 'خ', 'الدال': 'د', 'الذال': 'ذ', 'الراء': 'ر', 'الزاي': 'ز', 'السين': 'س', 'الشين': 'ش', 'الصاد': 'ص', 'الضاد': 'ض', 'الطاء': 'ط', 'الظاء': 'ظ', 'العين': 'ع', 'الغين': 'غ', 'الفاء': 'ف', 'القاف': 'ق', 'الكاف': 'ك', 'اللام': 'ل', 'الميم': 'م', 'النون': 'ن', 'الواو': 'و', 'الهاء': 'ه', 'الياء': 'ي', 'الزاء': 'ز', 'الطّاء': 'ط'}
PREF = ['است', 'ات', 'ان', 'ا', 'م', 'ت', 'ن', 'ي', 'س']
SUFF = ['ات', 'ان', 'ون', 'ين', 'ه', 'ي', 'ا', 'ت']
def stems(w):
    out = {}
    def add(x, sc):
        if len(x) >= 2 and (x not in out or out[x] > sc): out[x] = sc
    bases = {w: 0}
    for p in PREF:
        if w.startswith(p) and len(w) - len(p) >= 2: bases[w[len(p):]] = 1
    for x, sc in list(bases.items()):
        for q in SUFF:
            if x.endswith(q) and len(x) - len(q) >= 2: bases.setdefault(x[:-len(q)], sc + 1)
    for x, sc in bases.items():
        add(x, sc)
        add(x[0] + x[1:].replace('ا', ''), sc)
        add(x[0] + re.sub('[اوي]', '', x[1:]), sc + 2)
    return out
def qam_root(word, s):
    """القاموس بلا عناوين صريحة: الجذر من الباب (آخره) والفصل (أوله) وأول كلمة في الفقرة."""
    last = LNAME.get(s['bab']); first = LNAME.get(s['fasl'])
    if not last or not first: return ''
    w = nk(word)
    if w.startswith('ال'): w = w[2:]
    w = re.sub(f'[^{AR}]', '', w)
    if len(w) < 2: return ''
    st = stems(w); best = None
    for k, r in KEY.items():
        if not (k[0] == first or first == 'ء' and k[0] in 'اء'): continue
        if not (k[-1] == last or last in 'ويء' and k[-1] in 'ويءا'): continue
        forms = [(k, 0)]
        if len(k) == 3 and k[1] == k[2]: forms.append((k[:2], 1))
        if len(k) == 3 and k[2] in 'وي': forms.append((k[:2], 2))
        if len(k) == 3 and k[1] in 'وي': forms.append((k[0] + k[2], 2))
        for f, pen in forms:
            if f in st:
                sc = st[f] + pen
                if best is None or sc < best[0]: best = (sc, r)
    if best and best[0] <= 3: return best[1].replace('-', '')
    return '#nomatch'
BOOKS = {
  'khalil_ayn': ('AYN', True, h_perm),
  'ibn_durayd_jamhara': ('JAM', True, h_jam),
  'azhari_tahdhib': ('TAH', True, h_perm),
  'jawhari_sihah': ('SIH', True, h_sih),
  'ibn_faris_maqayis': ('MAQ', True, h_maq),
  'ibn_sida_muhkam': ('MUH', True, h_muh),
  'raghib_mufradat': ('RG', False, h_rg),
  'ibn_manzur_lisan': ('LIS', True, h_lis),
  'samin_umda': ('SM', True, h_sm),
  'firuzabadi_qamus': ('QAM', False, h_qam),
}
if __name__ == '__main__':
  res = {}
  for b, (f, multi, fn) in BOOKS.items():
    o = segments(f, multi, fn); res[b] = o
    n = sum(len(' '.join(' '.join(e['paras']) for e in v)) for v in o.values())
    print(b, 'roots', len(o), 'chars', n, file=sys.stderr)
  pickle.dump(res, open(sys.argv[2], 'wb'))
