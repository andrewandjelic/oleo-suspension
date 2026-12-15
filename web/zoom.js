// Any picture on the page opens full screen: a plus button in its corner, or a click on the picture itself.
// In the full-screen view the arrows step through every picture, a click on the picture switches between
// "fit the screen" and its real size, and Esc, Close or a click beside the picture shuts it.
const el = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...kids);
  return n;
};

// the widest file the picture's srcset offers
function largest(img) {
  let best = img.getAttribute('src'), width = 0;
  for (const part of (img.getAttribute('srcset') || '').split(',')) {
    const [url, w] = part.trim().split(/\s+/);
    if (url && parseInt(w, 10) > width) { best = url; width = parseInt(w, 10); }
  }
  return best;
}

export function mountZoom(root = document) {
  const imgs = [...root.querySelectorAll('figure > img')];
  if (!imgs.length) return;

  const cap = el('p', { class: 'f-cap' });
  const count = el('span', { class: 'f-count' });
  const big = el('img', { class: 'f-img', alt: '' });
  const size = el('button', { type: 'button', class: 'f-btn' }, 'Real size');
  const prev = el('button', { type: 'button', class: 'f-btn', 'aria-label': 'Previous picture' }, '\u2190');
  const next = el('button', { type: 'button', class: 'f-btn', 'aria-label': 'Next picture' }, '\u2192');
  const close = el('button', { type: 'button', class: 'f-btn' }, 'Close');
  const stage = el('div', { class: 'f-stage' }, big);
  const box = el('dialog', { class: 'full', 'aria-label': 'Picture, full size' },
    el('div', { class: 'f-bar' }, cap, el('div', { class: 'f-tools' }, count, size, prev, next, close)), stage);
  document.body.append(box);

  let at = 0;
  const real = (on) => {
    box.classList.toggle('real', on);
    size.textContent = on ? 'Fit the screen' : 'Real size';
    if (on) stage.scrollTo((stage.scrollWidth - stage.clientWidth) / 2, 0);
  };
  const show = (i) => {
    at = (i + imgs.length) % imgs.length;
    const img = imgs[at];
    real(false);
    big.src = largest(img);
    big.alt = img.alt;
    cap.textContent = img.parentElement.closest('figure').querySelector('figcaption')?.textContent || img.alt;
    count.textContent = `${at + 1} of ${imgs.length}`;
  };
  const open = (i) => { show(i); if (!box.open) box.showModal(); };

  size.addEventListener('click', () => real(!box.classList.contains('real')));
  big.addEventListener('click', () => real(!box.classList.contains('real')));
  prev.addEventListener('click', () => show(at - 1));
  next.addEventListener('click', () => show(at + 1));
  close.addEventListener('click', () => box.close());
  stage.addEventListener('click', (e) => { if (e.target === stage) box.close(); });
  box.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') show(at - 1);
    if (e.key === 'ArrowRight') show(at + 1);
  });

  imgs.forEach((img, i) => {
    const btn = el('button', { type: 'button', class: 'zoom-btn', 'aria-label': 'Show this picture full size', title: 'Full size' });
    btn.innerHTML = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3v10M3 8h10" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
    const wrap = el('span', { class: 'zoomable' });
    img.replaceWith(wrap);
    wrap.append(img, btn);
    btn.addEventListener('click', () => open(i));
    img.addEventListener('click', () => open(i));
  });
}
