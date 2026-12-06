// كلمات كل سورة مع جذرها وصرفها، تقرؤها صفحة الكلمة المعروضة في المتصفح (404.astro)
// للكلمات التي لا صفحة ثابتة لها.
import { surahs, ayat, wordById } from '../../../lib/data';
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
    words[id] = { t, plain, root, lemma, sarf, wazn, prefix, suffix, pos };
  }
  return new Response(JSON.stringify({ n, name: s.name, ayat: list.map((a) => a.words), words }), {
    headers: { 'Content-Type': 'application/json' },
  });
}
