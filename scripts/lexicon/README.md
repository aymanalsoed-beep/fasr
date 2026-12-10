# المادة كاملة في المعاجم وكتب الاشتقاق (content/mawad)

نصوص عشرة كتب من مستودعات OpenITI (نسخ الشاملة، وأرقام الأجزاء والصفحات فيها أرقام المطبوع نفسه الذي في خزانة المعارف)، تُقسم إلى مواد وتُربط بجذور القرآن (١٦٥١ جذرًا من src/data/quran.json):

| المفتاح | الكتاب | ملف OpenITI |
|---|---|---|
| AYN | العين | 0170KhalilFarahidi.Cayn.Shamela0001682 |
| JAM | جمهرة اللغة | 0321IbnDuraydAzdi.JamharatLugha.Shamela0007032 |
| TAH | تهذيب اللغة | 0370AbuMansurAzhari.TahdhibLugha.Shamela0007031 |
| SIH | الصحاح | 0393IbnHammadJawhari.SihahTajLugha.Shamela0023235 |
| MAQ | مقاييس اللغة | 0395IbnFarisQazwini.MucjamMaqayis.Shamela0021710 |
| MUH | المحكم | 0458IbnSidaMursi.MuhkamWaMuhit.Shamela0009757 |
| RG | المفردات | 0502RaghibIsbahani.Mufradat.Shamela0023636 |
| LIS | لسان العرب | 0711IbnManzurIfriqi.LisanCarab.Shamela0001687 (mARkdown) |
| SM | عمدة الحفاظ | 0756IbnYusufSaminHalabi.CumdatHuffaz.Sham19Y0017829 |
| QAM | القاموس المحيط | 0817MajdDinFiruzabadi.QamusMuhit.Shamela0007283 |

توضع الملفات باسم `<المفتاح>.txt` في مجلد، ثم:

```
python3 -I scripts/lexicon/parse.py <المجلد> /tmp/lex.pkl
python3 -I scripts/lexicon/export.py /tmp/lex.pkl content/mawad
```

- لكل كتاب قاعدة لعناوين مواده (`h_*` في parse.py). العين والتهذيب: «# سبت:» داخل باب حروفُه حروفها. اللسان: «### $ سبت:» أو «# فتح:» إذا وافق الباب والفصل. القاموس بلا عناوين: الجذر من الباب (آخره) والفصل (أوله) وأول كلمة في الفقرة.
- الموضع (ج/ص) من علامات PageVxxPyyy (العلامة في آخر الصفحة)، وطوبق في عينة مع فهرس الخزانة.
- النصوص بلا ضبط بالشكل (OpenITI يحذفه)، فتُعرض بعلامة «منقول من النسخة الرقمية، بلا ضبط».
- التغطية: اللسان ١٦١١ جذرًا، الصحاح ١٥٩٣، العين ١٥٢١، العمدة ١٥٢٢، المقاييس ١٥١٣، المفردات ١٤٩٧، القاموس ١٣٧٢، التهذيب ١٣٥٣، المحكم ١٠٥٨، الجمهرة ٦٤٢ (ترتيبها عسير).
