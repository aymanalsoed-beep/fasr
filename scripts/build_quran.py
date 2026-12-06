#!/usr/bin/env python3
"""يبني src/data/quran.json للمصحف كله (أو لسور محددة).

المدخلات في data/source/:
  kfgqpc-hafs-v30.json          نص مصحف مجمع الملك فهد (حفص، الإصدار 30) آيةً آية، وهو النص المعروض بخط المجمع
  imlaei-simple-wbw.json        النص الإملائي بلا تشكيل كلمةً كلمة (QUL)، للبحث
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

FIRST, LAST = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (1, 114)

# السور المدنية على مصحف المدينة النبوية؛ وما سواها مكي
MADANI = {2, 3, 4, 5, 8, 9, 13, 22, 24, 33, 47, 48, 49, 55, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 76, 98, 99, 110}
HARAKAT = re.compile(r"[\u064B-\u0655\u0670\u06D6-\u06ED\u0640\u08F0-\u08FF]")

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

# مواضع يختلف فيها تقسيم الكلمات بين مصحف المجمع والمدونة القرآنية (والمعتمد ترقيم المجمع):
#   join:  كلمتان في المجمع تقابلان كلمة واحدة في المدونة («بعد ما» = «بعدما»)
#   split: كلمة واحدة في المجمع تقابل كلمتين في المدونة («لوما» = «لو ما»)
# القيمة: (موضع الكلمة في المجمع، موضعها في المدونة)
WORD_SPLIT_DIFFS = {
    "2:181": ("join", 3, 3),    # بَعۡدَ مَا
    "8:6": ("join", 4, 4),      # بَعۡدَ مَا
    "13:37": ("join", 8, 8),    # بَعۡدَ مَا
    "37:130": ("join", 3, 3),   # إِلۡ يَاسِينَ
    "15:7": ("split", 1, 1),    # لَّوۡمَا
}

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
    simple = json.load(open(SRC / "imlaei-simple-wbw.json", encoding="utf-8"))
    mushaf = json.load(open(SRC / "kfgqpc-hafs-v30.json", encoding="utf-8"))
    morph = parse_morphology()

    surahs, ayat, words = [], {}, {}
    mismatch, used = [], set()
    for sura in mushaf["surahs"]:
        s = sura["number"]
        if not FIRST <= s <= LAST:
            continue
        name = HARAKAT.sub("", sura["name"]).replace("ٱ", "ا")
        surahs.append({"n": s, "name": name, "type": "مدنية" if s in MADANI else "مكية",
                       "ayat": len(sura["ayat"]), "bismillah": sura.get("bismillah")})
        for ay in sura["ayat"]:
            a = ay["ayah"]
            akey = f"{s}:{a}"
            entry_a = {"s": s, "a": a, "words": []}
            # علامتا الحزب «۞» والسجدة «۩» ليستا كلمتين، فتُحفظان علامتين على الآية
            tokens = []
            for tok in ay["text"].split():
                if tok == "۞":
                    entry_a["hizb"] = True
                elif tok == "۩":
                    entry_a["sajda"] = True
                else:
                    tokens.append(tok)
            diff = WORD_SPLIT_DIFFS.get(akey)
            for i, tok in enumerate(tokens, 1):
                key = f"{akey}:{i}"
                qi = i  # موضع الكلمة المقابلة في المدونة
                if diff and i > diff[1]:
                    qi = i - 1 if diff[0] == "join" else i + 1
                qkey = f"{akey}:{qi}"
                # النص الإملائي من QUL، وترقيمه يوافق المجمع إلا في موضعي التقسيم
                plain = simple.get(key) if akey not in ("15:7", "37:130") else None
                entry = {"t": tok, "plain": (plain or HARAKAT.sub("", tok).replace("ٱ", "ا")).replace("۞", "").replace("۩", "").strip()}
                if diff and diff[0] == "join" and i == diff[1] + 1:
                    entry.update({"pos": "P", "sarf": "حرف", "note": "كُتبت مع ما قبلها كلمة واحدة في المدونة القرآنية"})
                    if akey == "37:130":
                        entry.update(analyse(morph[f"{akey}:{diff[2]}"]))
                elif diff and diff[0] == "split" and i == diff[1]:
                    segs = morph[f"{akey}:{diff[2]}"] + morph[f"{akey}:{diff[2] + 1}"]
                    entry.update(analyse(segs))
                    entry["lemma"] = "لَوْما"
                    entry["sarf"] = "حرف تحضيض"
                elif qkey in morph:
                    entry.update(analyse(morph[qkey]))
                else:
                    mismatch.append(key)
                used.add(qkey)
                if diff and diff[0] == "split" and i == diff[1]:
                    used.add(f"{akey}:{diff[2] + 1}")
                words[key] = entry
                entry_a["words"].append(key)
            ayat[akey] = entry_a

    extra = [k for k in morph if k not in used]
    if mismatch or extra:
        sys.exit(f"كلمات المجمع لا تطابق المدونة القرآنية: بلا تحليل {mismatch[:10]}، زائدة في المدونة {extra[:10]}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"surahs": surahs, "ayat": ayat, "words": words}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    print(f"النص المعروض: مصحف المجمع V30 · {len(surahs)} سورة، {len(ayat)} آية، {len(words)} كلمة")


if __name__ == "__main__":
    main()
