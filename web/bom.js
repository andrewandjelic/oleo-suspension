// Parts list with links and costs, from data/bom.json (the Basic strut) or data/bom-pro.json (the Pro).
const money = (v) => (v == null ? 'not priced'
  : '$' + v.toLocaleString('en-US', { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }));
const whole = (v) => '$' + Math.round(v).toLocaleString('en-US');
const cents = (v) => Math.round(v * 100) / 100;
const KIND = { bought: 'Bought', modified: 'Bought, then altered', made: 'Made' };

function h(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (k === 'text') node.textContent = v; else node.setAttribute(k, v); }
  for (const kid of kids) if (kid != null) node.append(kid);
  return node;
}

// line drawings for the tools, which are not in the 3D model
const PICT = {
  bottle: 'M24 8h8v6c5 2 7 6 7 11v27a3 3 0 0 1-3 3H20a3 3 0 0 1-3-3V25c0-5 2-9 7-11z M22 4h12v4H22z',
  regulator: 'M12 30a10 10 0 1 0 20 0a10 10 0 1 0-20 0 M22 30l5-6 M32 30h8 M40 20a8 8 0 1 0 16 0a8 8 0 1 0-16 0 M48 20l3-4 M22 40v10h8',
  kit: 'M8 20h48v26H8z M22 20v-6h20v6 M14 36c8-10 14 8 22-2 M42 32a4 4 0 1 0 8 0a4 4 0 1 0-8 0',
  oil: 'M22 14h14l8 8v26a3 3 0 0 1-3 3H22a3 3 0 0 1-3-3V17a3 3 0 0 1 3-3z M26 8h8v6h-8z M25 32h13 M25 38h13',
  chuck: 'M8 42l22-22 6 6-22 22z M32 18l6-6 8 8-6 6 M38 38a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M47 38l3-5',
  valve: 'M26 6h12v10H26z M22 16h20v8H22z M28 24h8v14h-8z M24 38h16v6H24z M29 44h6v12h-6z',
};

function pictogram(it, cls) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 64 64');
  svg.setAttribute('class', cls);
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', 'Drawing: ' + it.part);
  const path = document.createElementNS(ns, 'path');
  path.setAttribute('d', PICT[it.pict]);
  svg.append(path);
  return svg;
}

// the small picture in the row, and the same picture large for the enlarged view
function picture(it, base, big = false) {
  if (it.icon) {
    const src = new URL('img/icons/' + it.icon + '-', base).href;
    if (big) return h('img', { class: 'z-img', src: src + '1080.webp', width: 1080, height: 1080,
      alt: "Render of the model's part: " + it.part });
    return h('img', { class: 'b-icon', src: src + '128.webp', srcset: src + '128.webp 1x, ' + src + '256.webp 2x',
      width: 64, height: 64, loading: 'lazy', alt: "Render of the model's part: " + it.part });
  }
  if (it.pict && PICT[it.pict]) return pictogram(it, big ? 'z-img b-pict' : 'b-icon b-pict');
  return null;
}

// One enlarged view for the whole list: click a picture, step with the arrows, Esc or a click outside closes it.
function zoomer(base, host) {
  const items = [];
  let at = 0;
  const stage = h('div', { class: 'z-stage' });
  const title = h('strong');
  const sub = h('span', { class: 'z-sub' });
  const count = h('span', { class: 'z-count' });
  const prev = h('button', { type: 'button', class: 'z-step', 'aria-label': 'Previous picture', text: '\u2190' });
  const next = h('button', { type: 'button', class: 'z-step', 'aria-label': 'Next picture', text: '\u2192' });
  const close = h('button', { type: 'button', class: 'z-close', text: 'Close' });
  const box = h('dialog', { class: 'zoom', 'aria-label': 'Enlarged picture of a part' },
    h('div', { class: 'z-bar' }, h('p', { class: 'z-cap' }, title, sub), close), stage,
    h('div', { class: 'z-foot' }, prev, count, next));
  const show = (i) => {
    at = (i + items.length) % items.length;
    const it = items[at];
    stage.replaceChildren(picture(it, base, true));
    title.textContent = it.part;
    sub.textContent = [it.number, KIND[it.kind]].filter(Boolean).join(' \u00b7 ');
    count.textContent = (at + 1) + ' of ' + items.length;
  };
  prev.addEventListener('click', () => show(at - 1));
  next.addEventListener('click', () => show(at + 1));
  close.addEventListener('click', () => box.close());
  box.addEventListener('click', (e) => { if (e.target === box) box.close(); });
  box.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') show(at - 1);
    if (e.key === 'ArrowRight') show(at + 1);
  });
  document.body.append(box);
  host.zoomBox = box;
  return (it) => {
    const small = picture(it, base);
    if (!small) return null;
    const i = items.push(it) - 1;
    const btn = h('button', { type: 'button', class: 'b-zoom', 'aria-label': 'Enlarge the picture of: ' + it.part,
      title: 'Click to enlarge' }, small);
    btn.addEventListener('click', () => { show(i); box.showModal(); });
    return btn;
  };
}

// variant '' = the Basic, '-pro' = the Pro. Calling it again on the same host swaps the list.
export async function mountBom(host, base = new URL('.', import.meta.url), variant = '') {
  const bom = await fetch(new URL(`data/bom${variant}.json`, base)).then((r) => r.json());
  if (host.zoomBox) host.zoomBox.remove();
  host.replaceChildren();
  const zoom = zoomer(base, host);
  let corner = 0, car = 0, estimated = 0, altered = 0;
  const made = [];
  for (const group of bom.groups) {
    const body = h('tbody');
    let sum = 0;
    for (const it of group.items) {
      const line = it.qty * (it.each || 0);
      sum += line;
      if (!it.basis.startsWith('listed')) estimated += line * (group.per === 'corner' ? 4 : 1);
      if (it.kind === 'made' && it.qty) made.push(it.part.split(':')[0].split(' with ')[0].toLowerCase());
      if (it.kind === 'modified') altered += 1;
      const name = h('td', {}, h('strong', { text: it.part }), it.number ? h('span', { class: 'b-num', text: it.number }) : null,
        it.note ? h('span', { class: 'b-note', text: it.note }) : null);
      const where = h('td', { class: 'b-where' });
      if (it.url) where.append(h('a', { href: it.url, rel: 'noopener', text: it.seller || 'link' }));
      else where.append(it.seller || (it.kind === 'made' ? 'Your lathe, or a machine shop' : 'No seller found yet'));
      body.append(h('tr', { class: 'b-' + it.kind + (it.qty ? '' : ' b-option') }, name,
        h('td', {}, h('span', { class: 'kind kind-' + it.kind, text: KIND[it.kind] })),
        where, h('td', { class: 'b-pic' }, zoom(it)),
        h('td', { class: 'b-n', text: it.qty ? String(it.qty) : 'option' }),
        h('td', { class: 'b-n', text: money(it.each) }), h('td', { class: 'b-n', text: it.qty ? money(cents(line)) : '' }),
        h('td', { class: 'b-basis', text: it.basis })));
    }
    if (group.per === 'corner') corner += sum; else car += sum;
    const table = h('table', { class: 'bom' },
      h('caption', { text: group.name + ', per ' + group.per }),
      h('thead', {}, h('tr', {}, ...['Part', 'Type', 'Where', 'Picture', 'Qty', 'Each', 'Line', 'Price basis'].map((t) => h('th', { text: t })))),
      body,
      h('tfoot', {}, h('tr', {}, h('td', { text: group.name + ' per ' + group.per }), h('td'), h('td'), h('td'), h('td'), h('td'),
        h('td', { class: 'b-n', text: money(cents(sum)) }), h('td'))));
    host.append(h('div', { class: 'bom-wrap' }, table));
  }
  host.totals = { corner, four: corner * 4, car: corner * 4 + car };
  const four = corner * 4, set = four + car;
  const ref = bom.reference;
  const both = ref.price + ref.kit_price;
  host.append(h('div', { class: 'bom-total' },
    h('p', {}, h('strong', { text: whole(corner) + ' per corner, ' + whole(four) + ' for four' }),
      '. Oil and the nitrogen tools add ' + whole(car) + ' once, which makes ' + whole(set) + ' for the car. ' + whole(estimated)
      + ' of that is an estimate or a price I could not confirm on the seller\'s own page; the rest is prices listed on ' + bom.checked + '.'),
    h('p', {}, h('strong', { text: 'Made: ' }), made.join(', ') + '. Everything else is bought, and ' + altered
      + ' of the bought lines need altering before they fit.'),
    h('p', {}, 'Not in the total: machining labour, filling the nitrogen cylinder, shipping and tax. For scale, the ', ref.name, ' is ',
      h('a', { href: ref.url, rel: 'noopener', text: whole(ref.price) }), ' and ' + ref.kit_name + ' is ',
      h('a', { href: ref.kit_url, rel: 'noopener', text: whole(ref.kit_price) }),
      ': ' + whole(both) + ' together, against ' + whole(set) + ' here (' + Math.round(set / both * 100) + ' %).')));
}
