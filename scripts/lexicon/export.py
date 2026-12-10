"""كتابة content/mawad/<الجذر>.json من ناتج parse.py.
python3 export.py <lex.pkl> <content/mawad>
"""
import sys, os, json, pickle, re
sys.path.insert(0, os.path.dirname(__file__))
from parse import nk
res = pickle.load(open(sys.argv[1], 'rb')); out = sys.argv[2]
os.makedirs(out, exist_ok=True)
roots = {}
for book, d in res.items():
    for root, ents in d.items():
        items = []
        for e in ents:
            paras = list(e['paras'])
            # فقرة العنوان وحده («[سبت]»، «(سبت)»، «السين والتاء والباء س ب ت»، «س ب ت:») تُحذف
            p0 = re.sub(r'\bAUTO\b', '', paras[0]).strip()
            if len(nk(p0)) <= len(nk(e['head'])) + 2 or re.fullmatch(r'[\[(]?[ء-ي ]{2,9}[\])]?:?', p0) \
               or (book == 'ibn_sida_muhkam' and len(paras) > 1 and len(p0) < 40):
                paras = paras[1:]
            paras = [re.sub(r'\bAUTO\b', '', p).strip() for p in paras]
            paras = [re.sub(r'^•\s*', '', p) for p in paras if p]
            merged = []
            for p in paras:
                if merged and '...' not in merged[-1] and '...' not in p and not re.search(r'[.،:؛!?»)\]}*]\s*$', merged[-1]):
                    merged[-1] += ' ' + p
                else: merged.append(p)
            paras = merged
            if paras: items.append({'loc': e['loc'], 'paras': paras})
        if items: roots.setdefault(root, {})[book] = items
for f in os.listdir(out):
    if f.endswith('.json'): os.remove(os.path.join(out, f))
for root, books in roots.items():
    json.dump({'root': root, 'books': books}, open(f'{out}/{root}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(roots), 'roots', file=sys.stderr)
