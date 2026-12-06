// فهرس البحث: يُولَّد وقت البناء ويُقرأ في المتصفح. يُستبدل لاحقًا بـ Meilisearch مع التطبيع نفسه.
import { words, roots, surahByNum, normalize, rootDisplay, gharibByWord } from '../lib/data';
export function GET() {
  const w = words.map((x) => {
    const [s, a] = x.id.split(':').map(Number);
    return [x.id, x.t, normalize(x.plain), x.root ?? '', `${surahByNum.get(s)!.name} ${a}`, gharibByWord.has(x.id) ? 1 : 0];
  });
  const r = roots.map((x) => [x, rootDisplay(x), x.replaceAll('-', '')]);
  return new Response(JSON.stringify({ w, r }), { headers: { 'Content-Type': 'application/json' } });
}
