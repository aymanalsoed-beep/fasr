#!/usr/bin/env python3
"""يبني src/data/quran.json لسور المرحلة (جزء عمّ افتراضيًا).

المدخلات في data/source/:
  kfgqpc-hafs-v30-juz30.json    نص مصحف المجمع (حفص، الإصدار 30) آيةً آية، وهو النص المعروض بخط المجمع
  uthmani-wbw-juz30.json        نص الكلمات بالرسم العثماني (QUL، نمط التنزيل)، احتياطي إن غاب نص المجمع
  imlaei-simple-wbw-juz30.json  النص الإملائي بلا تشكيل، للبحث
  quran-morphology.txt          التحليل الصرفي من Quranic Arabic Corpus (GNU، غير تجاري مع ذكر المصدر)

الاستعمال: python3 scripts/build_quran.py [أول_سورة] [آخر_سورة]
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "source"
OUT = ROOT / "src" / "data" / "quran.json"

FIRST, LAST = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (78, 114)

# أسماء السور ونوعها (مكية/مدنية) على مصحف المدينة
SURAHS = {
    78: ("النبأ", "مكية"), 79: ("النازعات", "مكية"), 80: ("عبس", "مكية"),
    81: ("التكوير", "مكية"), 82: ("الانفطار", "مكية"), 83: ("المطففين", "مكية"),
    84: ("الانشقاق", "مكية"), 85: ("البروج", "مكية"), 86: ("الطارق", "مكية"),
    87: ("الأعلى", "مكية"), 88: ("الغاشية", "مكية"), 89: ("الفجر", "مكية"),
    90: ("البلد", "مكية"), 91: ("الشمس", "مكية"), 92: ("الليل", "مكية"),
    93: ("الضحى", "مكية"), 94: ("الشرح", "مكية"), 95: ("التين", "مكية"),
    96: ("العلق", "مكية"), 97: ("القدر", "مكية"), 98: ("البينة", "مدنية"),
    99: ("الزلزلة", "مدنية"), 100: ("العاديات", "مكية"), 101: ("القارعة", "مكية"),
    102: ("التكاثر", "مكية"), 103: ("العصر", "مكية"), 104: ("الهمزة", "مكية"),
    105: ("الفيل", "مكية"), 106: ("قريش", "مكية"), 107: ("الماعون", "مكية"),
    108: ("الكوثر", "مكية"), 109: ("الكافرون", "مكية"), 110: ("النصر", "مدنية"),
    111: ("المسد", "مكية"), 112: ("الإخلاص", "مكية"), 113: ("الفلق", "مكية"),
    114: ("الناس", "مكية"),
}

VERB_FORMS = {
    "1": "فَعَلَ", "2": "فَعَّلَ", "3": "فاعَلَ", "4": "أَفْعَلَ", "5": "تَفَعَّلَ",
    "6": "تَفاعَلَ", "7": "انْفَعَلَ", "8": "افْتَعَلَ", "9": "افْعَلَّ", "10": "اسْتَفْعَلَ",
    "11": "افْعالَّ", "12": "افْعَوْعَلَ",
}
ASPECT = {"PERF": "ماضٍ", "IMPF": "مضارع", "IMPV": "أمر"}
MOOD = {"IND": "مرفوع", "SUBJ": "منصوب", "JUS": "مجزوم"}
CASE = {"NOM": "مرفوع", "ACC": "منصوب", "GEN": "مجرور"}
NOUN_KIND = {
    "ACT_PCPL": "اسم فاعل", "PASS_PCPL": "اسم مفعول", "VN": "مصدر",
    "PN": "علم", "ADJ": "صفة", "PRON": "ضمير", "DEM": "اسم إشارة",
    "REL": "اسم موصول", "T": "ظرف زمان", "LOC": "ظرف مكان", "INTG": "اسم استفهام",
    "COND": "اسم شرط",
}
PERSON = {"1": "متكلم", "2": "مخاطب", "3": "غائب"}
GENDER = {"M": "مذكر", "F": "مؤنث"}
NUMBER = {"S": "مفرد", "D": "مثنى", "P": "جمع"}
POS = {"N": "اسم", "V": "فعل", "P": "حرف"}

DIGITS = re.compile(r"^[٠-٩۰-۹]+$")


def root_id(letters: str) -> str:
    """الجذر بالصيغة المشتركة بين مواقع العائلة: حروف بينها شَرطة (س-أ-ل)."""
    return "-".join(letters)


def person_text(tag: str):
    m = re.fullmatch(r"([123])?([MF])?([SDP])?", tag)
    if not m or not any(m.groups()):
        return None
    p, g, n = m.groups()
    parts = [PERSON.get(p or "", ""), NUMBER.get(n or "", ""), GENDER.get(g or "", "")]
    return " ".join(x for x in parts if x)


def parse_morphology():
    """يجمع مقاطع كل كلمة، ويختار الجذع (المقطع الذي ليس سابقة ولا لاحقة)."""
    words = {}
    with open(SRC / "quran-morphology.txt", encoding="utf-8") as f:
        for line in f:
            loc, form, pos, feats = line.rstrip("\n").split("\t")
            s, a, w, _seg = loc.split(":")
            if not FIRST <= int(s) <= LAST:
                continue
            key = f"{s}:{a}:{w}"
            words.setdefault(key, []).append((form, pos, feats.split("|")))
    return words


def analyse(segments):
    stem = None
    for form, pos, feats in segments:
        if "PREF" in feats or "SUFF" in feats:
            continue
        stem = (form, pos, feats)
        break
    if stem is None:
        stem = segments[0]
    _form, pos, feats = stem
    info = {"pos": pos}
    sarf = [POS.get(pos, pos)]
    for ft in feats:
        if ft.startswith("ROOT:"):
            info["root"] = root_id(ft[5:])
        elif ft.startswith("LEM:"):
            info["lemma"] = ft[4:]
        elif ft.startswith("VF:"):
            info["wazn"] = VERB_FORMS.get(ft[3:])
        elif ft.startswith("MOOD:"):
            sarf.append(MOOD.get(ft[5:], ""))
        elif ft in ASPECT:
            sarf.append(ASPECT[ft])
        elif ft in CASE:
            sarf.append(CASE[ft])
        elif ft in NOUN_KIND:
            sarf.append(NOUN_KIND[ft])
        elif ft == "PASS":
            sarf.append("مبني للمجهول")
        else:
            pt = person_text(ft)
            if pt and pos != "P":
                sarf.append(pt)
    if pos == "V" and "wazn" not in info:
        info["wazn"] = VERB_FORMS["1"]
    prefixes = [f for f, p, ft in segments if "PREF" in ft]
    suffixes = [f for f, p, ft in segments if "SUFF" in ft]
    if prefixes:
        info["prefix"] = "".join(prefixes)
    if suffixes:
        info["suffix"] = "".join(suffixes)
    info["sarf"] = "، ".join(x for x in sarf if x)
    return info


def main():
    uthmani = json.load(open(SRC / "uthmani-wbw-juz30.json", encoding="utf-8"))
    # نص المجمع: تُقسم الآية على المسافات، فتطابق كلماتها ترقيم المدونة القرآنية.
    # علامة الحزب «۞» ليست كلمة، فتُحفظ علامةً على الآية.
    kfgqpc, hizb, bismillah = {}, set(), {}
    kf_path = SRC / "kfgqpc-hafs-v30-juz30.json"
    if kf_path.exists():
        for sura in json.load(open(kf_path, encoding="utf-8"))["surahs"]:
            bismillah[sura["number"]] = sura.get("bismillah")
            for ay in sura["ayat"]:
                tokens = ay["text"].split()
                if tokens and tokens[0] == "۞":
                    hizb.add(f'{sura["number"]}:{ay["ayah"]}')
                    tokens = tokens[1:]
                for i, tok in enumerate(tokens, 1):
                    kfgqpc[f'{sura["number"]}:{ay["ayah"]}:{i}'] = tok
    simple = json.load(open(SRC / "imlaei-simple-wbw-juz30.json", encoding="utf-8"))
    morph = parse_morphology()

    surahs, ayat, words = [], {}, {}
    for key, text in uthmani.items():
        s, a, w = (int(x) for x in key.split(":"))
        if not FIRST <= s <= LAST or DIGITS.match(text.strip()):
            continue  # رقم الآية في ملف QUL ليس كلمة
        akey = f"{s}:{a}"
        ayat.setdefault(akey, {"s": s, "a": a, "words": []})["words"].append(key)
        entry = {"t": kfgqpc.get(key, text), "plain": simple.get(key, "").replace("۞", "").replace("۩", "").strip()}
        if key in morph:
            entry.update(analyse(morph[key]))
        words[key] = entry

    for akey in hizb:
        if akey in ayat:
            ayat[akey]["hizb"] = True
    if kfgqpc:
        counts = {}
        for k in kfgqpc:
            a = k.rsplit(":", 1)[0]
            counts[a] = counts.get(a, 0) + 1
        diff = [a for a in ayat if counts.get(a) != len(ayat[a]["words"])]
        if diff:
            sys.exit(f"عدد كلمات نص المجمع يخالف المدونة في: {diff[:10]}")

    for s in range(FIRST, LAST + 1):
        count = sum(1 for k in ayat if int(k.split(":")[0]) == s)
        name, kind = SURAHS[s]
        surahs.append({"n": s, "name": name, "type": kind, "ayat": count, "bismillah": bismillah.get(s)})

    missing = [k for k in words if "pos" not in words[k]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"surahs": surahs, "ayat": ayat, "words": words}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"النص المعروض: {'مصحف المجمع V30' if kfgqpc else 'QUL/التنزيل'}")
    print(f"{len(surahs)} سورة، {len(ayat)} آية، {len(words)} كلمة؛ بلا تحليل صرفي: {len(missing)}")


if __name__ == "__main__":
    main()
