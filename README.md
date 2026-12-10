# مخزن نصوص كتب التفسير لموقع فسر

فرع بيانات فقط (لا شيفرة فيه)، يُنشر مع الموقع تحت `/t/` في سير النشر.
- `t/<n>/i.json` فهرس الكتاب رقم n في `content/tafsir/books.json`.
- `t/<n>/<سورة>-<أول آية>.json.gz` قطعة مضغوطة بنصوص المقاطع.
بُني بـ `scripts/build_tafsir_store.py` من نسخ QUL (spa5k/tafsir_api@311a038، MIT).
