import fs from 'node:fs';
import path from 'node:path';

// طبقة البيانات: تقرأ نص القرآن (src/data/quran.json) والمحتوى العلمي (content/)
// وتبني منها الفهارس التي تحتاجها الصفحات وقت البناء.
// حين تنتقل البيانات إلى Supabase تُستبدل هذه الدوال باستعلامات، وتبقى الصفحات كما هي.



export type Word = {
  id: string; t: string; plain: string; pos: string;
  root?: string; lemma?: string; wazn?: string; sarf: string;
  prefix?: string; suffix?: string;
};
export type Ayah = { id: string; s: number; a: number; words: string[]; hizb?: boolean };
export type Surah = { n: number; name: string; type: string; ayat: number; bismillah?: string | null };
export type Book = {
  title: string; author: string; death?: number | null; kind: string;
  arrangement?: string; edition?: string; core?: boolean;
};
export type Naql = {
  book: string; loc?: string; text?: string; voice?: 'own' | 'reported';
  speaker?: string; note?: string; verified?: boolean | string;
  shahid?: { v: string; n?: string }[];
};
export type GharibEntry = {
  id: string; lafz: string; root: string; locations: string[]; degree: number;
  meaning?: string; status: string; nuqul: Naql[]; note?: string | null;
  occurrences_note?: string; by_usage?: boolean; implicit?: boolean; ishtiqaq?: Naql[];
};
export type LexiconEntry = {
  root: string; display: string; word?: string | null; asl?: string;
  lexicon_count?: number; status: string; normalization?: string | null;
  editor_note?: string | null;
  entries: { book: string; loc: string; texts: string[]; note?: string | null; verified?: boolean }[];
};

const Q = JSON.parse(fs.readFileSync(path.resolve(process.cwd(), 'src/data/quran.json'), 'utf8')) as {
  surahs: Surah[];
  ayat: Record<string, Omit<Ayah, 'id'>>;
  words: Record<string, Omit<Word, 'id'>>;
};

export const surahs: Surah[] = Q.surahs;
export const surahByNum = new Map(surahs.map((s) => [s.n, s]));
export const ayat: Ayah[] = Object.entries(Q.ayat).map(([id, a]) => ({ id, ...a }));
export const ayahById = new Map(ayat.map((a) => [a.id, a]));
export const words: Word[] = Object.entries(Q.words).map(([id, w]) => ({ id, ...w }));
export const wordById = new Map(words.map((w) => [w.id, w]));


// ── المحتوى العلمي: كل ملف JSON في مجلده يُقرأ تلقائيًا ──
// تُقرأ بـ fs وقت البناء لا بـ import، لأن ملفات الإعراب كبيرة (التفصيل للمصحف كله)، ولا يصل منها شيء إلى المتصفح.
const CONTENT = path.resolve(process.cwd(), 'content');
const readDir = (d: string): Record<string, unknown> => {
  const dir = path.join(CONTENT, d);
  if (!fs.existsSync(dir)) return {};
  return Object.fromEntries(
    fs.readdirSync(dir).filter((f) => f.endsWith('.json')).sort()
      .map((f) => [f, JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'))]),
  );
};
export const books = JSON.parse(fs.readFileSync(path.join(CONTENT, 'books.json'), 'utf8')) as Record<string, Book>;
const gharibFiles = readDir('gharib');
const lexiconFiles = readDir('lexicon');
const irabFiles = readDir('irab');

/** يوحّد صيغة الجذر: «ثجج» أو «ث ج ج» أو «ث-ج-ج» ← «ث-ج-ج». */
export function normRoot(r: string | null | undefined): string | undefined {
  if (!r) return undefined;
  return [...r.replace(/[\s\-ـ]/g, '')].join('-');
}

export const gharib: GharibEntry[] = Object.values(gharibFiles)
  .flat()
  .map((e: any) => ({ ...e, root: normRoot(e.root) }));

/** مداخل الغريب لكل كلمة: بموضعها، أو بلفظها المجرد في كل مواضعه (للكتب المرتبة على الحروف). */
export const gharibByWord = new Map<string, GharibEntry[]>();
for (const g of gharib) {
  for (const loc of g.locations) {
    const list = gharibByWord.get(loc) ?? [];
    list.push(g);
    gharibByWord.set(loc, list);
  }
}

export const lexicon: LexiconEntry[] = Object.values(lexiconFiles).map((e: any) => ({
  ...e, root: normRoot(e.root)!,
}));
export const lexiconByRoot = new Map(lexicon.map((l) => [l.root, l]));

// نص المادة كاملًا في المعاجم وكتب الاشتقاق: content/mawad/<الجذر>.json (يولّده scripts/lexicon)
// يُقرأ عند بناء صفحة الجذر وحدها، لأن مجموعه كبير.
export type Madda = { loc: string; paras: string[] };
const MAWAD = path.join(CONTENT, 'mawad');
export const mawadRoots = new Set(fs.existsSync(MAWAD) ? fs.readdirSync(MAWAD).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)) : []);
let _mawadByBook: Map<string, string[]> | undefined;
/** الجذور التي لكل كتاب فيها مادة (لصفحة الكتاب). */
export function mawadByBook() {
  if (_mawadByBook) return _mawadByBook;
  _mawadByBook = new Map();
  for (const r of mawadRoots) {
    const d = JSON.parse(fs.readFileSync(path.join(MAWAD, `${r}.json`), 'utf8')) as { books: Record<string, unknown> };
    for (const b of Object.keys(d.books)) _mawadByBook.set(b, [...(_mawadByBook.get(b) ?? []), r]);
  }
  return _mawadByBook;
}
export function mawadFor(root: string): [string, Madda[]][] {
  if (!mawadRoots.has(root)) return [];
  const d = JSON.parse(fs.readFileSync(path.join(MAWAD, `${root}.json`), 'utf8')) as { books: Record<string, Madda[]> };
  // المقاييس أولًا (لأنه كتاب الأصول والاشتقاق)، ثم بوفيات المؤلفين
  return Object.entries(d.books).sort(([a], [b]) =>
    a === 'ibn_faris_maqayis' ? -1 : b === 'ibn_faris_maqayis' ? 1 : (books[a]?.death ?? 9999) - (books[b]?.death ?? 9999));
}

// الإعراب: ملف لكل سورة بصيغة مسار الإعراب (ayat[].words[].i3rab ...)
export type IrabWord = { id: string; i3rab?: { fn: string; text: string }[] };
export type IrabAyah = {
  id: string; words: IrabWord[];
  sentences?: { fn: string; text: string }[];
  readings?: { label: string; preferred?: boolean; text: string; by?: string[] }[];
  sarf?: [string, string][]; balagha?: BalaghaNote[];
  refs?: Record<string, string>;
  quotes?: { work: string; vol?: string; page?: string; text: string; stance?: string; speaker?: string; verified?: string }[];
  tafseel?: { pages: [number, number]; text: string; footnotes?: { n: number; text: string }[] };
};
export type BalaghaNote = {
  type: string; span: [string, string]; note: string;
  quotes?: { work: string; vol?: string; page?: string; text: string; verified?: string }[];
};
export type IrabWork = { title: string; author: string; death?: number; layer: number; rights?: string; visible?: boolean };
export const irabWorks: Record<string, IrabWork> = {};
export const irabFunctions = new Map<string, string>();
export const balaghaTypes = new Map<string, { name: string; ilm: string }>();
export const irabByAyah = new Map<string, IrabAyah>();
export const irabByWord = new Map<string, IrabWord>();
for (const f of Object.values(irabFiles) as any[]) {
  Object.assign(irabWorks, f.works ?? {});
  for (const fn of f.functions ?? []) irabFunctions.set(fn.code, fn.name);
  for (const b of f.balagha_types ?? []) balaghaTypes.set(b.code, { name: b.name, ilm: b.ilm });
  for (const a of f.ayat ?? []) {
    irabByAyah.set(a.id, a);
    for (const w of a.words ?? []) irabByWord.set(w.id, w);
  }
}
/** النكات البلاغية التي يشمل نطاقها الكلمة. */
export function balaghaForWord(id: string): BalaghaNote[] {
  const [s, a, w] = id.split(':').map(Number);
  const list = irabByAyah.get(`${s}:${a}`)?.balagha;
  if (!Array.isArray(list)) return [];
  return list.filter((b) => {
    if (!b?.span) return false;
    const from = Number(b.span[0].split(':')[2]), to = Number(b.span[1].split(':')[2]);
    return w >= from && w <= to;
  });
}
/** المصادر التي قرر صاحب الموقع إخفاءها (visible: false) لا تُعرض. */
export const workVisible = (id: string) => irabWorks[id]?.visible !== false;

// ── صفحات المصحف (مصحف المدينة 1421هـ، 604 صفحات) ──
export type MushafToken = [string, string] | [0, string, number]; // [كلمة، رمز] أو [0، رمز، رقم الآية]
export type MushafLine = { t: 's'; s: number } | { t: 'b' } | { t: 'a'; c: number; k: MushafToken[] };
const MP = JSON.parse(fs.readFileSync(path.resolve(process.cwd(), 'src/data/mushaf-pages.json'), 'utf8')) as {
  edition: string; pages: { p: number; l: MushafLine[] }[];
  surah_start: Record<number, number>; juz_start: Record<number, number>; hizb_start: Record<number, number>;
  word_page: Record<string, number>;
};
export const mushafPages = MP.pages;
export const mushafEdition = MP.edition;
export const surahStart = MP.surah_start;
export const juzStart = MP.juz_start;
export const hizbStart = MP.hizb_start;
export const wordPage = (id: string) => MP.word_page[id];
export const ayahPage = (s: number, a: number) => MP.word_page[`${s}:${a}:1`];
export const juzOfPage = (p: number) => { let j = 1; for (let i = 1; i <= 30; i++) if (juzStart[i] <= p) j = i; return j; };
export const hizbOfPage = (p: number) => { let h = 1; for (let i = 1; i <= 60; i++) if (hizbStart[i] <= p) h = i; return h; };

// ── صفحات الكلمات الثابتة ──
// تُولَّد صفحة ثابتة لكل كلمة في سور المرحلة الأولى (جزء عمّ) ولكل كلمة لها مادة،
// وتُعرض بقية كلمات المصحف في المتصفح من ملف السورة (src/pages/404.astro)، حتى لا يتجاوز الموقع حجم الاستضافة.
export const PHASE_FROM_SURAH = 78;
/** الكلمة التي لا يفسرها إلا كتاب معاصر (مدخل آلي درجته ٠) تُعرض في المتصفح من /data/s/<س>.json، توفيرًا لحجم الموقع. */
export const onlyModernGharib = (id: string) => {
  const list = gharibByWord.get(id);
  return !!list && list.every((g: any) => g.auto && g.degree === 0);
};
export const hasStaticPage = (id: string) =>
  Number(id.split(':')[0]) >= PHASE_FROM_SURAH ||
  (gharibByWord.has(id) && !onlyModernGharib(id)) ||
  !!irabByWord.get(id)?.i3rab?.length;

// ── الجذور ──
export const wordsByRoot = new Map<string, Word[]>();
for (const w of words) {
  if (!w.root) continue;
  const list = wordsByRoot.get(w.root) ?? [];
  list.push(w);
  wordsByRoot.set(w.root, list);
}
export const roots = [...wordsByRoot.keys()].sort((a, b) => a.localeCompare(b, 'ar'));

// ── أدوات ──
const AR_DIGITS = '٠١٢٣٤٥٦٧٨٩';
export const ar = (n: number | string) => String(n).replace(/\d/g, (d) => AR_DIGITS[+d]);

/** العدد مع معدوده: مرة واحدة، مرتان، ٣ مرات، ١١ مرة. */
export function counted(n: number, [one, two, few, many]: [string, string, string, string]) {
  if (n === 1) return one;
  if (n === 2) return two;
  const m = n % 100;
  return `${ar(n)} ${m >= 3 && m <= 10 ? few : many}`;
}
export const TIMES: [string, string, string, string] = ['مرة واحدة', 'مرتين', 'مرات', 'مرة'];
export const FORMS: [string, string, string, string] = ['صيغة واحدة', 'صيغتين', 'صيغ', 'صيغة'];

export const rootDisplay = (r: string) => r.replaceAll('-', ' ');

/** تطبيع للبحث: حذف التشكيل، وتوحيد الهمزات والتاء المربوطة والألف المقصورة. */
export function normalize(s: string): string {
  return s
    .replace(/[ؐ-ًؚ-ٰٟۖ-ۭـ]/g, '')
    .replace(/[أإآٱ]/g, 'ا')
    .replace(/ى/g, 'ي')
    .replace(/ة/g, 'ه')
    .replace(/ؤ/g, 'و')
    .replace(/ئ/g, 'ي')
    .trim();
}

const BASE = import.meta.env.BASE_URL.replace(/\/$/, '');
/** رابط داخلي مع مسار الموقع. */
export const url = {
  home: () => `${BASE}/`,
  surah: (s: number) => `${BASE}/سورة/${s}/`,
  ayah: (s: number, a: number) => `${BASE}/آية/${s}/${a}/`,
  word: (id: string) => `${BASE}/كلمة/${id}/`,
  root: (r: string) => `${BASE}/جذر/${r}/`,
  book: (id: string) => `${BASE}/كتاب/${id}/`,
  page: (p: string) => `${BASE}/${p}/`,
  mushaf: (p: number) => `${BASE}/صفحة/${p}/`,
  asset: (p: string) => `${BASE}/${p}`,
};

export function ayahText(a: Ayah) {
  return a.words.map((id) => wordById.get(id)!.t).join(' ');
}

export function bookLabel(id: string) {
  const b = books[id] ?? (irabWorks[id] ? { title: irabWorks[id].title, author: irabWorks[id].author, death: irabWorks[id].death } : null);
  if (!b) return { title: id, author: '', death: null as number | null | undefined };
  return b;
}

export function deathOf(id: string): number {
  return books[id]?.death ?? irabWorks[id]?.death ?? 9999;
}

// ── كتب التفسير (ما بعد المأثور): الفهرس في content/tafsir، والنصوص تُجلب على جهة العميل آيةً آية ──
export interface TafsirBook { slug: string; cat: string; title: string; author: string; death?: number; cover?: number; about?: string; edition?: { text: string; shamela: number; openiti: string; multiVol: boolean } }
export const tafsirMeta = JSON.parse(fs.readFileSync(path.join(CONTENT, 'tafsir/books.json'), 'utf8')) as {
  source: { name: string; repo: string; version: string; license: string; origin: string };
  categories: { id: string; label: string; note: string }[];
  books: TafsirBook[];
};
const tafsirIdx = JSON.parse(fs.readFileSync(path.join(CONTENT, 'tafsir/spans.json'), 'utf8')) as {
  spans: Record<string, Record<string, [number, number][]>>;
  miss: Record<string, Record<string, number[] | 'all'>>;
};
const tafsirSpans = tafsirIdx.spans;
/** أرقام الكتب (بترتيبها في books.json) التي ليس لها كلام على الآية */
export function tafsirMissingFor(s: number, a: number): number[] {
  return tafsirMeta.books.flatMap((b, i) => {
    const m = tafsirIdx.miss[b.slug]?.[String(s)];
    return m === 'all' || m?.includes(a) ? [i] : [];
  });
}
/** مدى المقطع الذي يفسّر الآية في كل كتاب: [من، إلى] */
export function tafsirSpansFor(s: number, a: number): Record<string, [number, number]> {
  const out: Record<string, [number, number]> = {};
  for (const b of tafsirMeta.books) {
    const g = tafsirSpans[b.slug]?.[String(s)]?.find(([f, t]) => f <= a && a <= t);
    out[b.slug] = g ?? [a, a];
  }
  return out;
}

const tafsirPages = JSON.parse(fs.readFileSync(path.join(CONTENT, 'tafsir/pages.json'), 'utf8')).pages as Record<string, Record<string, [number, number, number, number]>>;
/** الجزء والصفحة لمقطع الآية في كل كتاب له طبعة مُطابَقة: [ج، ص، ج إلى، ص إلى] */
export function tafsirPagesFor(s: number, a: number): Record<string, [number, number, number, number]> {
  const sp = tafsirSpansFor(s, a), out: Record<string, [number, number, number, number]> = {};
  for (const b of tafsirMeta.books) {
    const v = tafsirPages[b.slug]?.[`${s}:${sp[b.slug][0]}`];
    if (v) out[b.slug] = v;
  }
  return out;
}
