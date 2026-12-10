// أدوات عرض مشتركة بين «موسوعة التفسير المأثور» و«الدر المنثور» في تبويب المأثور.
const AR = '٠١٢٣٤٥٦٧٨٩';
export function ar(x: unknown) { return String(x).replace(/\d/g, (d) => AR[+d]); }
export function esc(x: unknown) { return String(x ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' } as Record<string, string>)[c]); }
export function quran(x: string) { return esc(x).replace(/﴿[^﴾]*﴾/g, (m) => `<span class="q">${m}</span>`); }
export const GENS: [string, string][] = [['nabi', 'المرفوع إلى النبي ﷺ'], ['sahabi', 'الصحابة'], ['tabii', 'التابعون'], ['atba', 'أتباع التابعين ومن بعدهم'], ['x', 'آخرون']];
export type Sayable = { s?: string; g?: string; d?: number; m?: number };
export function genOf(i: Sayable) { return i.m ? 'nabi' : (i.g || 'x'); }
const SHOW = 3; // آثار القائل الواحد الظاهرة قبل «عرض الباقي»
function count(n: number) { return `${ar(n)} ${n > 2 && n < 11 ? 'آثار' : 'أثر'}`; }

/** يجمع الآثار بالطبقة ثم بالقائل مرتبين بالوفاة، ويطوي ما زاد على ثلاثة آثار للقائل الواحد. */
export function groupBySayer<T extends Sayable>(items: T[], itemHtml: (i: T) => string) {
  let html = '';
  for (const [g, label] of GENS) {
    const its = items.filter((i) => genOf(i) === g);
    if (!its.length) continue;
    const sayers = new Map<string, T[]>();
    for (const i of its) { const k = i.s || '—'; if (!sayers.has(k)) sayers.set(k, []); sayers.get(k)!.push(i); }
    const sorted = [...sayers.entries()].sort((p, q) => (p[1][0].d ?? 999) - (q[1][0].d ?? 999));
    html += `<h4 class="athar-gen">${label} <span class="meta">${ar(its.length)}</span></h4>`;
    html += sorted.map(([name, xs]) => {
      const extra = xs.length - SHOW > 1 ? xs.length - SHOW : 0;
      const shown = extra ? xs.slice(0, SHOW) : xs;
      return `<div class="athar-sayer"><header><b>${esc(name)}</b>${xs[0].d ? `<span class="meta">ت ${ar(xs[0].d)}هـ</span>` : ''}<span class="meta">${count(xs.length)}</span></header>`
        + shown.map((i) => `<div class="athar-item">${itemHtml(i)}</div>`).join('')
        + (extra ? `<div class="athar-rest" hidden>${xs.slice(SHOW).map((i) => `<div class="athar-item">${itemHtml(i)}</div>`).join('')}</div><button type="button" class="athar-more" data-more>عرض ${count(extra)} أخرى لـ${esc(name)}</button>` : '')
        + '</div>';
    }).join('');
  }
  return html;
}

/** يطوي نص كل أثر طويل (أكثر من نحو ثلاثة أسطر) مع زر «تتمة الأثر». يُستدعى بعد كل رسم. */
const LONG = 420;
export function foldify(root: HTMLElement) {
  for (const p of root.querySelectorAll<HTMLElement>('.athar-x:not([data-f])')) {
    p.dataset.f = '1';
    if ((p.textContent ?? '').length < LONG) continue;
    p.classList.add('fold');
    p.insertAdjacentHTML('afterend', '<button type="button" class="athar-more" data-unfold>تتمة الأثر</button>');
  }
  if (root.dataset.foldBound) return;
  root.dataset.foldBound = '1';
  root.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button.athar-more');
    if (!b) return;
    if (b.hasAttribute('data-unfold')) {
      const p = b.previousElementSibling as HTMLElement;
      const open = p.classList.toggle('fold') === false;
      b.textContent = open ? 'اطوِ الأثر' : 'تتمة الأثر';
    } else if (b.hasAttribute('data-more')) {
      const rest = b.previousElementSibling as HTMLElement;
      rest.hidden = false; b.remove();
    }
  });
}
