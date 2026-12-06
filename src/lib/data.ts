// طبقة البيانات: تقرأ نص القرآن (src/data/quran.json) والمحتوى العلمي (content/)
// وتبني منها الفهارس التي تحتاجها الصفحات وقت البناء.
// حين تنتقل البيانات إلى Supabase تُستبدل هذه الدوال باستعلامات، وتبقى الصفحات كما هي.

import quran from '../data/quran.json';
import family from '../../family/manifest.json';
import booksJson from '../../content/books.json';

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

const Q = quran as unknown as {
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
export const books = booksJson as Record<string, Book>;

// ── المحتوى العلمي: كل ملف JSON في مجلده يُقرأ تلقائيًا ──
const gharibFiles = import.meta.glob('../../content/gharib/*.json', { eager: true, import: 'default' });
const lexiconFiles = import.meta.glob('../../content/lexicon/*.json', { eager: true, import: 'default' });
const irabFiles = import.meta.glob('../../content/irab/*.json', { eager: true, import: 'default' });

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
/** رابط داخلي مع مسار الموقع. الأنماط مشتركة مع أسرة المواقع (family/manifest.json). */
export const url = {
  home: () => `${BASE}/`,
  surah: (s: number) => `${BASE}/سورة/${s}/`,
  ayah: (s: number, a: number) => `${BASE}/آية/${s}/${a}/`,
  word: (id: string) => `${BASE}/كلمة/${id}/`,
  root: (r: string) => `${BASE}/جذر/${r}/`,
  book: (id: string) => `${BASE}/كتاب/${id}/`,
  page: (p: string) => `${BASE}/${p}/`,
  asset: (p: string) => `${BASE}/${p}`,
};

export type FamilyRef = { ayah?: string; word?: string; root?: string; surah?: number };
/** رابط الموضع نفسه في موقع آخر من الأسرة، أو صفحته الرئيسة إن لم يعتمد نمط الروابط بعد. */
export function familyLink(siteId: string, ref: FamilyRef): string | null {
  const site = (family as any).sites.find((x: any) => x.id === siteId);
  if (!site?.home) return null;
  const p = site.patterns ?? {};
  const fill = (tpl: string, vals: Record<string, string | number>) =>
    tpl.replace(/\{(\w+)\}/g, (_, k) => String(vals[k]));
  if (ref.word && p.word) {
    const [s, a, w] = ref.word.split(':');
    return site.home + fill(p.word, { s, a, w });
  }
  if (ref.ayah && p.ayah) {
    const [s, a] = ref.ayah.split(':');
    return site.home + fill(p.ayah, { s, a });
  }
  if (ref.root && p.root) return site.home + fill(p.root, { root: ref.root });
  if (ref.surah && p.surah) return site.home + fill(p.surah, { s: ref.surah });
  return site.home;
}
export const familySites = (family as any).sites as {
  id: string; name: string; domain: string; home: string | null; color: string; status?: string;
}[];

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
