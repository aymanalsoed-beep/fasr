"""يبني content/tafsir/spans.json: لكل كتاب تفسير ولكل سورة المقاطع التي تفسّر أكثر من آية معًا.

المصدر: مستودع spa5k/tafsir_api (نسخ QUL من طرتيل)، آية آية؛ والمقطع الذي يفسّر عدة آيات
يتكرر نصه في كل آية منها، فنستخرج من تكراره المتتابع مدى المقطع [من، إلى].
الاستعمال: python3 scripts/build_tafsir_spans.py [مجلد_نسخة_محلية]
بلا مجلد يُنزَّل من raw.githubusercontent.com بالإصدار المثبت في content/tafsir/books.json.
"""
import json, os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
meta = json.load(open(f'{ROOT}/content/tafsir/books.json'))
local = sys.argv[1] if len(sys.argv) > 1 else None

def load(slug, n):
    if local:
        return json.load(open(f'{local}/{slug}/{n}.json'))
    u = f"https://raw.githubusercontent.com/spa5k/tafsir_api/{meta['source']['version']}/tafsir/{slug}/{n}.json"
    return json.load(urllib.request.urlopen(u, timeout=60))

out = {}
for b in meta['books']:
    slug = b['slug']; per = {}
    for n in range(1, 115):
        rows = load(slug, n); groups = []; prev = None
        for r in rows:
            t = (r.get('text') or '').strip()
            if t and prev and t == prev[0] and r['ayah'] == groups[-1][1] + 1:
                groups[-1][1] = r['ayah']
            elif t:
                groups.append([r['ayah'], r['ayah']])
            prev = (t,)
        multi = [g for g in groups if g[1] > g[0]]
        if multi: per[str(n)] = multi
    out[slug] = per
    print(slug, sum(len(v) for v in per.values()), 'مقطعًا متعدد الآيات')
json.dump(out, open(f'{ROOT}/content/tafsir/spans.json', 'w'), ensure_ascii=False, separators=(',', ':'))
