// يفحص ملفات المحتوى قبل البناء: المعرّفات موجودة، والكتب معرّفة، والجذور بالصيغة المعتمدة.
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const quran = JSON.parse(fs.readFileSync(path.join(root, 'src/data/quran.json'), 'utf8'));
const books = JSON.parse(fs.readFileSync(path.join(root, 'content/books.json'), 'utf8'));
const errors = [];
const warn = [];
const readDir = (d) => fs.existsSync(path.join(root, d)) ? fs.readdirSync(path.join(root, d)).filter((f) => f.endsWith('.json')).map((f) => [path.join(d, f), JSON.parse(fs.readFileSync(path.join(root, d, f), 'utf8'))]) : [];
const ROOT_RE = /^[ء-ي](-[ء-ي]){1,4}$/;
const inJuz = () => true;

for (const [f, list] of readDir('content/gharib')) {
  for (const g of list) {
    if (!g.id || !g.lafz) errors.push(`${f}: مدخل بلا id أو lafz`);
    if (g.root && !ROOT_RE.test(g.root)) warn.push(`${f} ${g.id}: الجذر «${g.root}» ليس بصيغة ث-ج-ج`);
    for (const loc of g.locations ?? []) if (inJuz(loc) && !quran.words[loc]) errors.push(`${f} ${g.id}: الموضع ${loc} غير موجود`);
    for (const n of g.nuqul ?? []) if (!books[n.book]) errors.push(`${f} ${g.id}: الكتاب «${n.book}» غير معرّف في books.json`);
  }
}
for (const [f, l] of readDir('content/lexicon')) {
  if (!ROOT_RE.test(l.root)) warn.push(`${f}: الجذر «${l.root}» ليس بصيغة ث-ج-ج`);
  if (l.word && !quran.words[l.word]) errors.push(`${f}: الكلمة ${l.word} غير موجودة`);
  for (const e of l.entries ?? []) if (!books[e.book]) errors.push(`${f}: الكتاب «${e.book}» غير معرّف في books.json`);
}
const qroots = new Set(Object.values(quran.words).map((w) => w.root).filter(Boolean));
for (const [f, m] of readDir('content/mawad')) {
  if (!qroots.has(m.root)) errors.push(`${f}: الجذر «${m.root}» ليس من جذور القرآن`);
  for (const [b, items] of Object.entries(m.books ?? {})) {
    if (!books[b]) errors.push(`${f}: الكتاب «${b}» غير معرّف في books.json`);
    for (const it of items) if (!it.loc || !it.paras?.length) errors.push(`${f}: مادة ${b} بلا موضع أو نص`);
  }
}
for (const [f, s] of readDir('content/irab')) {
  for (const a of s.ayat ?? []) {
    if (!quran.ayat[a.id]) errors.push(`${f}: الآية ${a.id} غير موجودة`);
    for (const w of a.words ?? []) if (!quran.words[w.id]) errors.push(`${f}: الكلمة ${w.id} غير موجودة`);
  }
}
for (const w of warn) console.warn('تنبيه:', w);
if (errors.length) { for (const e of errors) console.error('خطأ:', e); process.exit(1); }
console.log('المحتوى سليم.');
