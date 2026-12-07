"""يطابق نص كتاب تفسير من نسخ QUL بنسخته في OpenITI (المأخوذة من الشاملة بترقيم المطبوع)،
فيستخرج لكل مقطع الجزء والصفحة في أوله وآخره. علامة OpenITI «PageVxxPyyy» تأتي في آخر الصفحة yyy.
الاستعمال: python3 scripts/align_tafsir_pages.py <ملف_OpenITI> <مجلد_QUL_للكتاب> 78-114 > out.json
تحقق: الطبري والقرطبي وغيرهما على الإخلاص ١ وعبس ١ و٢٤ طابقت فهرس خزانة المعارف."""
import json, re, sys, bisect
# usage: align.py <openiti_file> <qul_dir_for_book> <suras e.g. 78-114>
oi, qdir, rng = sys.argv[1], sys.argv[2], sys.argv[3]
a, b = map(int, rng.split('-'))
H = re.compile(r'[ً-ٰٟـۖ-ۭ]')
def norm(t):
    t = H.sub('', t)
    t = re.sub('[إأآٱ]', 'ا', t); t = t.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    return t
raw = open(oi, encoding='utf-8').read()
raw = raw[raw.find('#META#Header#End#') + 17:] if '#META#Header#End#' in raw else raw
# build normalized letters-only stream with page boundaries
pages = []  # (stream_pos, vol, page) for page END markers
out = []; pos = 0
for tok in re.split(r'(PageV\d+P\d+)', raw):
    m = re.fullmatch(r'PageV(\d+)P(\d+)', tok)
    if m: pages.append((pos, int(m.group(1)), int(m.group(2)))); continue
    s = re.sub(r'ms\d+|~~|###|\|+|#', ' ', tok)
    s = norm(s); s = re.sub(r'[^ء-ي]+', '', s)
    out.append(s); pos += len(s)
S = ''.join(out); ends = [p[0] for p in pages]
def page_at(i):
    k = bisect.bisect_right(ends, i)
    return pages[k][1:] if k < len(pages) else None
res = {}; cur = 0; miss = 0
for su in range(a, b + 1):
    rows = json.load(open(f'{qdir}/{su}.json')); prev = None
    for r in rows:
        t = (r.get('text') or '').strip()
        if not t or t == prev: prev = t; continue
        prev = t
        body = re.sub(r'\[\[.*?\]\]', '', t, flags=re.S)
        L = re.sub(r'[^ء-ي]+', '', norm(body))
        hit = None
        for off in (0, 40, 120, 300, 600, 1000):
            probe = L[off:off + 70]
            if len(probe) < 40: break
            i = S.find(probe, cur)
            if i >= 0 and (cur == 0 or i - cur < 400_000):
                hit = max(i - off, cur); break
        if hit is None:
            miss += 1; continue
        cur = hit + 10
        v, p = page_at(hit)
        # end page
        j = hit + max(len(L) - 30, 0)
        v2, p2 = page_at(min(j, len(S) - 1))
        res[f'{su}:{r["ayah"]}'] = [v, p, v2, p2]
print(json.dumps({'n': len(res), 'miss': miss}), file=sys.stderr)
print(json.dumps(res))
