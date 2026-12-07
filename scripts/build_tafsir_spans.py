"""يبني content/tafsir/spans.json: لكل كتاب تفسير ولكل سورة المقاطع التي تفسّر أكثر من آية معًا.

المصدر: مستودع spa5k/tafsir_api (نسخ QUL من طرتيل)، آية آية؛ والمقطع الذي يفسّر عدة آيات
يتكرر نصه في كل آية منها، فنستخرج من تكراره المتتابع مدى المقطع [من، إلى].
الاستعمال: python3 scripts/build_tafsir_spans.py [مجلد_نسخة_محلية]
بلا مجلد يُنزَّل من raw.githubusercontent.com بالإصدار المثبت في content/tafsir/books.json.
"""
import json, os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
meta = json.load(open(f'{ROOT}/content/tafsir/books.json'))
AYAT = {x['n']: x['ayat'] for x in json.load(open(f'{ROOT}/src/data/quran.json'))['surahs']}
local = sys.argv[1] if len(sys.argv) > 1 else None

def load(slug, n):
    if local:
        return json.load(open(f'{local}/{slug}/{n}.json'))
    u = f"https://raw.githubusercontent.com/spa5k/tafsir_api/{meta['source']['version']}/tafsir/{slug}/{n}.json"
    return json.load(urllib.request.urlopen(u, timeout=60))

out = {}; miss = {}; cover = {}
for b in meta['books']:
    slug = b['slug']; per = {}; mp = {}; cover[slug] = 0
    for n in range(1, 115):
        rows = load(slug, n); groups = []; prev = None
        for r in rows:
            t = (r.get('text') or '').strip()
            if t and prev and t == prev[0] and r['ayah'] == groups[-1][1] + 1:
                groups[-1][1] = r['ayah']
            elif t:
                groups.append([r['ayah'], r['ayah']])
            prev = (t,)
        have = {r['ayah'] for r in rows if (r.get('text') or '').strip()}
        cover[slug] += len(have)
        gone = [a for a in range(1, AYAT[n] + 1) if a not in have]
        if gone: mp[str(n)] = 'all' if len(gone) == AYAT[n] else gone
        multi = [g for g in groups if g[1] > g[0]]
        if multi: per[str(n)] = multi
    out[slug] = per
    if mp: miss[slug] = mp
    print(slug, sum(len(v) for v in per.values()), 'مقطعًا متعدد الآيات')
# الآيات التي ليس للكتاب فيها كلام (لتظليله في صفحتها كما يفعل الباحث القرآني)، وعدد الآيات المغطاة
out = {'spans': out, 'miss': miss, 'cover': cover}
json.dump(out, open(f'{ROOT}/content/tafsir/spans.json', 'w'), ensure_ascii=False, separators=(',', ':'))

# عدد الآيات التي للكتاب فيها كلام، يُعرض في بطاقة الكتاب
for b in meta['books']: b['cover'] = cover[b['slug']]
json.dump(meta, open(f'{ROOT}/content/tafsir/books.json', 'w'), ensure_ascii=False, indent=1)
