// فهرس البحث: صيغ الكلمات بلا تكرار (الصيغة، والنص، وأول موضع، وعدد المواضع، والجذر، وهل هي من الغريب).
// يُولَّد وقت البناء ويُقرأ في المتصفح. يُستبدل لاحقًا بـ Meilisearch مع التطبيع نفسه.
import { words, roots, surahByNum, normalize, rootDisplay, gharibByWord } from '../lib/data';
export function GET() {
  const forms = new Map<string, [string, string, string, number, string, number]>();
  for (const x of words) {
    const n = normalize(x.plain);
    const f = forms.get(n);
    if (f) { f[3]++; if (gharibByWord.has(x.id)) f[5] = 1; continue; }
    forms.set(n, [n, x.t, x.id, 1, x.root ?? '', gharibByWord.has(x.id) ? 1 : 0]);
  }
  const w = [...forms.values()].map((f) => {
    const [s, a] = f[2].split(':').map(Number);
    return [...f, `${surahByNum.get(s)!.name} ${a}`];
  });
  const r = roots.map((x) => [x, rootDisplay(x), x.replaceAll('-', '')]);
  return new Response(JSON.stringify({ w, r }), { headers: { 'Content-Type': 'application/json' } });
}
