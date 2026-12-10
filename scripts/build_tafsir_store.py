"""يبني مخزن نصوص كتب التفسير الذي يُنشر مع الموقع (لا يُحفظ في git لحجمه):
  <out>/<n>/i.json            فهرس الكتاب n (ترتيبه في content/tafsir/books.json): {سورة: [أول آية في كل قطعة]}
  <out>/<n>/<s>-<a>.json.gz   قطعة مضغوطة: [{"a":[من،إلى],"t":نص}] لمقاطع متتالية، نحو ١٥٠ ك.ب قبل الضغط
المتصفح يفك الضغط بـ DecompressionStream. المصدر نسخة QUL المثبتة في books.json (مجلد محلي أو تنزيل).
الاستعمال: python3 scripts/build_tafsir_store.py <مجلد_QUL> <مجلد_الخرج>
"""
import gzip, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
meta = json.load(open(f'{ROOT}/content/tafsir/books.json'))
src, out = sys.argv[1], sys.argv[2]
LIMIT = 150_000
tot_raw = tot_gz = files = 0
for n, b in enumerate(meta['books']):
    d = f'{out}/{n}'; os.makedirs(d, exist_ok=True); idx = {}
    for s in range(1, 115):
        rows = json.load(open(f'{src}/{b["slug"]}/{s}.json'))
        segs = []
        for r in rows:
            t = (r.get('text') or '').strip()
            if not t: continue
            if segs and segs[-1]['t'] == t and segs[-1]['a'][1] == r['ayah'] - 1: segs[-1]['a'][1] = r['ayah']
            else: segs.append({'a': [r['ayah'], r['ayah']], 't': t})
        chunks, cur, size = [], [], 0
        for g in segs:
            L = len(g['t'].encode())
            if cur and size + L > LIMIT: chunks.append(cur); cur, size = [], 0
            cur.append(g); size += L
        if cur: chunks.append(cur)
        if chunks: idx[s] = [c[0]['a'][0] for c in chunks]
        for c in chunks:
            raw = json.dumps(c, ensure_ascii=False, separators=(',', ':')).encode()
            gz = gzip.compress(raw, 9, mtime=0)
            open(f'{d}/{s}-{c[0]["a"][0]}.json.gz', 'wb').write(gz)
            tot_raw += len(raw); tot_gz += len(gz); files += 1
    json.dump(idx, open(f'{d}/i.json', 'w'), separators=(',', ':'))
print(f'{files} قطعة، {tot_raw/1e6:.0f} م.ب قبل الضغط، {tot_gz/1e6:.0f} م.ب بعده')
