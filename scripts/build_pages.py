#!/usr/bin/env python3
"""يبني src/data/mushaf-pages.json: صفحات مصحف المدينة (طبعة 1421هـ، 604 صفحات × 15 سطرًا)
وموضع كل كلمة فيها، لعرض المصحف بالصفحات بخطوط صفحاته (QPC V2).

المدخلات من مكتبة QUL (وهي في مستودع مرقوم: data/mushaf-data/qul):
  layouts/qpc-v2-15-lines/qpc-v2-15-lines.db   أسطر كل صفحة ونوعها وأول كلمة فيها وآخرها
  text-word/qpc-v2-wbw.json                     رمز كل كلمة في خط صفحتها
  text-word/uthmani-wbw.json                    لمعرفة رؤوس الآي (رقم الآية كلمة في ملفات QUL)
ومعها meta.json من مرقوم لبدايات السور والأجزاء والأحزاب.

الاستعمال: python3 scripts/build_pages.py <مجلد qul> <ملف meta.json من مرقوم>
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "data" / "mushaf-pages.json"
DIGITS = re.compile(r"^[٠-٩]+$")


def fasr_id(s, a, w):
    """ترقيم QUL يوافق ترقيم المجمع (المعتمد في فسر) إلا في موضعين."""
    if (s, a) == (15, 7):          # QUL: «لو» «ما» كلمتان، والمجمع: «لوما» كلمة
        return f"{s}:{a}:{1 if w <= 2 else w - 1}"
    if (s, a) == (37, 130) and w >= 4:  # QUL: «إل ياسين» كلمة، والمجمع: كلمتان
        return f"{s}:{a}:{w + 1}"
    return f"{s}:{a}:{w}"


def main(qul, meta_path):
    qul = Path(qul)
    glyphs = json.load(open(qul / "text-word/qpc-v2-wbw.json", encoding="utf-8"))
    uthmani = json.load(open(qul / "text-word/uthmani-wbw.json", encoding="utf-8"))
    by_id = {g["id"]: (k, g["text"]) for k, g in glyphs.items()}
    db = sqlite3.connect(qul / "layouts/qpc-v2-15-lines/qpc-v2-15-lines.db")
    pages = {}
    for page, line, ltype, centered, fw, lw, surah in db.execute(
            "SELECT page_number, line_number, line_type, is_centered, first_word_id, last_word_id, surah_number FROM pages ORDER BY page_number, line_number"):
        L = pages.setdefault(page, [])
        if ltype == "surah_name":
            L.append({"t": "s", "s": int(surah)})
        elif ltype == "basmallah":
            L.append({"t": "b"})
        else:
            toks = []
            seen = set()
            for gid in range(int(fw), int(lw) + 1):
                loc, g = by_id[gid]
                s, a, w = (int(x) for x in loc.split(":"))
                if DIGITS.match(uthmani[loc]["text"].strip()):
                    toks.append([0, g, a])                    # رأس آية: [0، الرمز، رقم الآية]
                else:
                    fid = fasr_id(s, a, w)
                    if fid in seen:                           # «لو ما» في 15:7: كلمتا QUL رابطهما واحد
                        toks[-1][1] += g
                        continue
                    seen.add(fid)
                    toks.append([fid, g])
            L.append({"t": "a", "c": 1 if centered else 0, "k": toks})
    meta = json.load(open(meta_path, encoding="utf-8"))["layouts"]["v2"]
    word_page = {}
    for p, lines in pages.items():
        for L in lines:
            for t in L.get("k", []):
                if t[0]:
                    word_page.setdefault(t[0], p)
    if "37:130:4" not in word_page:      # «إل ياسين» رمز واحد في خط الصفحة، فالكلمة الثانية في صفحة الأولى
        word_page["37:130:4"] = word_page["37:130:3"]
    out = {
        "edition": "مصحف المدينة النبوية، طبعة 1421هـ (QPC V2)",
        "pages": [{"p": p, "l": pages[p]} for p in sorted(pages)],
        "surah_start": {int(k): v for k, v in meta["surah_start"].items()},
        "juz_start": {int(k): v for k, v in meta["juz_start"].items()},
        "hizb_start": {int(k): v for k, v in meta["hizb_start"].items()},
        "word_page": word_page,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(pages)} صفحة، {len(word_page)} كلمة")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
