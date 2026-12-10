// كلمات كل سورة مع جذرها وصرفها، تقرؤها صفحة الكلمة المعروضة في المتصفح (404.astro)
// للكلمات التي لا صفحة ثابتة لها.
import { surahs, ayat, wordById, gharibByWord, hasStaticPage, books } from '../../../lib/data';
export function getStaticPaths() {
  return surahs.map((s) => ({ params: { n: String(s.n) } }));
}
export function GET({ params }: { params: { n: string } }) {
  const n = Number(params.n);
  const s = surahs.find((x) => x.n === n)!;
  const list = ayat.filter((a) => a.s === n);
  const words: Record<string, unknown> = {};
  for (const a of list) for (const id of a.words) {
    const { t, plain, root, lemma, sarf, wazn, prefix, suffix, pos } = wordById.get(id)!;
    const rec: Record<string, unknown> = { t, plain, root, lemma, sarf, wazn, prefix, suffix, pos };
    // نقول الغريب للكلمات التي لا صفحة ثابتة لها (ما فسرته الكتب المعاصرة وحدها)
    const gh = !hasStaticPage(id) ? gharibByWord.get(id) : undefined;
    if (gh) rec.gharib = gh.flatMap((g: any) => g.nuqul.map((q: any) => ({
      b: books[q.book]?.title ?? q.book, au: books[q.book]?.author ?? '', loc: q.loc, text: q.text, note: q.note,
    })));
    words[id] = rec;
  }
  return new Response(JSON.stringify({ n, name: s.name, ayat: list.map((a) => a.words), words }), {
    headers: { 'Content-Type': 'application/json' },
  });
}
