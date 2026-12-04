/* ==========================================================================
   Cinematic Bible: router, views, interactions (no build step, no deps)
   ========================================================================== */

/* ---- config: how media is served -----------------------------------------
   'b2'     → our own PRIVATE Backblaze bucket, read through a download authorization
              token in ./data/b2-token.json (regenerated every few days by Actions)
   'remote' → hotlink the original CDN (fallback; nothing is stored in this repo)
   'local'  → use ./assets/media/<same path>  (for a private/offline copy)
   'none'   → no media, typographic placeholders only

   In 'b2' mode every media element also carries the source CDN URL as data-fallback, so an
   expired or missing token degrades to the original CDN instead of breaking the page.
   ------------------------------------------------------------------------- */
window.CB_CONFIG = {
  assetMode: 'b2',
  tokenUrl: './data/b2-token.json',
  remoteBase: 'https://asset.melies.co/cinematic-techniques/',
  localBase: './assets/media/'
};

const CFG = window.CB_CONFIG;
const REMOTE_ORIGIN = 'https://asset.melies.co/cinematic-techniques/';
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

const esc = (s = '') => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** Media URL resolver: single switch for asset strategy. */
function media(url) {
  if (!url) return '';
  if (CFG.assetMode === 'none') return '';
  if (CFG.assetMode === 'local') return CFG.localBase + url.replace(REMOTE_ORIGIN, '');
  const b2 = CFG._b2;
  if (CFG.assetMode === 'b2' && b2) {
    const key = url.replace(REMOTE_ORIGIN, '');
    return `${b2.downloadUrl}/file/${b2.bucket}/${key}?Authorization=${encodeURIComponent(b2.token)}`;
  }
  return url;                                  // 'remote', or 'b2' without a usable token
}

/** The source CDN URL for an asset, used as the one-shot fallback when the mirror fails. */
function fallbackOf(url) {
  if (!url) return '';
  return (CFG.assetMode === 'b2' && CFG._b2) ? url : '';
}

/** src plus its fallback, pre-escaped for template literals. */
function mediaAttrs(url) {
  const primary = media(url);
  const fb = fallbackOf(url);
  return `src="${esc(primary)}"${fb && fb !== primary ? ` data-fallback="${esc(fb)}"` : ''}`;
}

/** Inline copy → html. Supports [label](/cinematic-techniques/cat/slug) and *Film*. */
function inline(text = '') {
  let s = esc(text);
  s = s.replace(/\[([^\]]+)\]\((\/cinematic-techniques\/[^)]+)\)/g, (m, label, path) => {
    const parts = path.split('/').filter(Boolean); // cinematic-techniques, cat, slug
    if (parts.length >= 3) return `<a href="#/t/${parts[1]}/${parts[2]}">${label}</a>`;
    return `<a href="#/c/${parts[1] || ''}">${label}</a>`;
  });
  s = s.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  return s;
}

const state = {
  catalog: null,
  byPath: new Map(),
  categories: [],
  catBySlug: new Map(),
  bookmarks: new Set(JSON.parse(localStorage.getItem('cb:bookmarks') || '[]')),
  techniqueCache: new Map()
};

const saveBookmarks = () => localStorage.setItem('cb:bookmarks', JSON.stringify([...state.bookmarks]));
const isBookmarked = path => state.bookmarks.has(path);

/* ---------------- data ---------------- */

async function loadData() {
  const [catalog, categories] = await Promise.all([
    fetch('./data/catalog.json').then(r => r.json()),
    fetch('./data/categories.json').then(r => r.json())
  ]);
  state.catalog = catalog.techniques;
  state.catalog.forEach(t => state.byPath.set(`${t.category}/${t.slug}`, t));
  state.categories = categories;
  categories.forEach(c => state.catBySlug.set(c.slug, c));
}

async function technique(category, slug) {
  const key = `${category}/${slug}`;
  if (state.techniqueCache.has(key)) return state.techniqueCache.get(key);
  const res = await fetch(`./data/techniques/${category}__${slug}.json`);
  if (!res.ok) throw new Error('Technique not found');
  const data = await res.json();
  state.techniqueCache.set(key, data);
  return data;
}

const inCategory = t => state.catalog.filter(x => x.category === t.category).sort((a, b) => a.title.localeCompare(b.title));

/* ---------------- chrome ---------------- */

function renderSidebar(activeSlug) {
  const nav = $('#nav');
  const rows = state.categories.map(c => `
    <a class="nav__item${activeSlug === c.slug ? ' is-active' : ''}" href="#/c/${c.slug}">
      <span class="nav__dot" style="background:${hue(c.slug)}"></span>
      <span class="nav__label">${esc(c.title.replace(/ (Techniques|and|,).*$/, ''))}</span>
      <span class="nav__count">${c.count}</span>
    </a>`).join('');
  nav.innerHTML = `
    <a class="nav__item nav__item--all${activeSlug === '__all' ? ' is-active' : ''}" href="#/all"><span class="nav__label">All techniques</span><span class="nav__count">${state.catalog.length}</span></a>
    <a class="nav__item${activeSlug === '__bm' ? ' is-active' : ''}" href="#/bookmarks"><span class="nav__label">Bookmarks</span><span class="nav__count" id="bm-count">${state.bookmarks.size}</span></a>
    <div class="nav__section">The bible</div>
    ${rows}`;
}

const hue = slug => {
  let h = 0;
  for (const ch of slug) h = (h * 31 + ch.charCodeAt(0)) % 360;
  return `hsl(${h} 62% 58%)`;
};

function updateBookmarkCount() {
  const el = $('#bm-count');
  if (el) el.textContent = state.bookmarks.size;
}

function topbar(crumbs, actions = '') {
  return `
    <button class="icon-btn mobile-nav-toggle" id="nav-toggle" aria-label="Open navigation">☰</button>
    <nav class="topbar__crumb">${crumbs}</nav>
    <span class="topbar__spacer"></span>
    ${actions}`;
}

/* ---------------- tiles ---------------- */

function tile(item, { badge = '', plain = false } = {}) {
  const thumb = media(item.thumb);
  const video = media(item.video);
  if (plain || !thumb) {
    const cat = state.catBySlug.get(item.category);
    return `<a class="tile tile--plain" href="#/t/${item.category}/${item.slug}">
      <span><span class="tile__name">${esc(item.title)}</span>
      <span class="tile__sub">${esc((cat ? cat.title : item.category).replace(/ (Techniques|and.*)$/, ''))}</span></span>
    </a>`;
  }
  return `<a class="tile" href="#/t/${item.category}/${item.slug}" data-preview>
    <span class="tile__media">
      <img ${mediaAttrs(item.thumb)} alt="${esc(item.title)}" loading="lazy" decoding="async">
      ${video ? `<video ${mediaAttrs(item.video)} muted loop playsinline preload="none" data-preview-video></video>` : ''}
    </span>
    <span class="tile__scrim"></span>
    ${badge ? `<span class="tile__badge">${esc(badge)}</span>` : ''}
    <span class="tile__cap"><span class="tile__name">${esc(item.title)}</span>${video ? '<span class="tile__play">▶</span>' : ''}</span>
  </a>`;
}

function wall(items, opts = {}) {
  if (!items.length) return `<p class="empty">Nothing here yet.</p>`;
  return `<div class="wall">${items.map(i => tile(i, opts)).join('')}</div>`;
}

/* ---------------- views ---------------- */

function viewHome() {
  const cats = state.categories;
  const videos = state.catalog.filter(t => t.video).length;
  const catCards = cats.map(c => {
    const stills = c.items.slice(0, 3).map(i => {
      const t = state.byPath.get(`${c.slug}/${i.path.split('/').pop()}`);
      const u = t ? media(t.thumb) : '';
      return `<span style="${u ? `background-image:url('${esc(u)}')` : ''}"></span>`;
    }).join('');
    return `<a class="cat-card" href="#/c/${c.slug}">
      <span class="cat-card__stills">${stills}</span>
      <span class="cat-card__count">${c.count} techniques</span>
      <h3 class="cat-card__title">${esc(c.title.replace(/ (Techniques|and|,).*$/, ''))}</h3>
      <p class="cat-card__lede">${esc((c.lede || '').split('. ')[0])}.</p>
      <span class="cat-card__go">Open →</span>
    </a>`;
  }).join('');

  const featured = state.catalog.filter(t => t.video).slice(0, 12);
  const bookmarked = state.catalog.filter(t => isBookmarked(t.path));

  $('#view').innerHTML = `
    ${topbar('<span>Cinematic Bible</span>')}
    <header class="hero">
      <p class="eyebrow">Cinematography · Lighting · Prompts</p>
      <h1>Every shot has a job.<br>Learn the move, then prompt it.</h1>
      <p class="lede">A working reference for camera movement, framing, lighting, composition, colour, editing and look presets, each entry names the narrative job, the physics, the mistakes it gets confused with, and a ready prompt.</p>
      <div class="hero__stats">
        <span><span class="stat__num">${state.catalog.length}</span><span class="stat__label">Techniques</span></span>
        <span><span class="stat__num">${cats.length}</span><span class="stat__label">Categories</span></span>
        <span><span class="stat__num">${videos}</span><span class="stat__label">Motion demos</span></span>
      </div>
      <div class="hero__actions">
        <a class="btn" href="#/all">Browse all techniques</a>
        <button class="btn btn--ghost" data-open-search>Search the bible</button>
      </div>
    </header>
    <div class="notice"><strong>Attribution &amp; asset policy:</strong> text and media in this viewer come from <a href="https://melies.co/cinematic-techniques" target="_blank" rel="noopener">melies.co/cinematic-techniques</a> and remain © YUKI CAPITAL. Media is served from our own mirror of those files, read <code>LEGAL.md</code>.</div>
    ${bookmarked.length ? `<div class="section-head"><h2>Your bookmarks</h2><span class="hint">${bookmarked.length} saved locally</span></div>${wall(bookmarked)}` : ''}
    <div class="section-head"><h2>Browse by category</h2><span class="spacer"></span><span class="hint">${cats.length} groups</span></div>
    <div class="cat-grid">${catCards}</div>
    <div class="section-head"><h2>Techniques with motion demos</h2><span class="spacer"></span><span class="hint">hover a tile to preview</span></div>
    ${wall(featured, { badge: 'demo' })}
    <p class="footnote">Source site: <a href="https://melies.co/cinematic-techniques" target="_blank" rel="noopener">melies.co/cinematic-techniques</a> · This viewer is an independent study of that reference and is not affiliated with Melies.</p>`;
}

function viewCategory(slug) {
  const cat = state.catBySlug.get(slug);
  if (!cat) return viewNotFound();
  const items = cat.items.map(i => state.byPath.get(`${slug}/${i.path.split('/').pop()}`)).filter(Boolean);
  $('#view').innerHTML = `
    ${topbar(`<a href="#/">Cinematic Bible</a><span>/</span><span>${esc(cat.title)}</span>`)}
    <header class="page-head">
      <p class="eyebrow">Category</p>
      <h1>${esc(cat.title)}</h1>
      <p class="lede">${inline(cat.lede)}</p>
      <p class="body-copy">${inline(cat.body)}</p>
      ${cat.see_also.length ? `<div class="chips">${cat.see_also.map(s => `<a class="chip chip--link" href="#/c/${s.path.split('/').pop()}">${esc(s.title)}</a>`).join('')}</div>` : ''}
    </header>
    <div class="section-head"><h2>${items.length} techniques</h2><span class="spacer"></span><span class="hint">hover for motion preview</span></div>
    ${wall(items)}`;
}

async function viewTechnique(category, slug) {
  let t;
  try {
    t = await technique(category, slug);
  } catch (e) {
    return viewNotFound();
  }
  const cat = state.catBySlug.get(category);
  const siblings = inCategory(t);
  const idx = siblings.findIndex(x => x.slug === slug);
  const prev = siblings[idx - 1];
  const next = siblings[idx + 1];
  const video = media(t.assets.video_main);
  const strip = media(t.assets.strip);

  const sections = [
    ['narrative', 'Narrative function', t.narrative, 'narrative'],
    ['how', 'How it works', t.how, 'how'],
    ['when', 'When to use it', t.when, 'when']
  ];
  const secHtml = sections.map(([id, label, paras]) => paras.length ? `
    <section id="${id}" class="section">
      <h2>${esc(label)}</h2>
      ${paras.map(p => `<p>${inline(p)}</p>`).join('')}
    </section>` : '').join('');

  const cousins = t.cousins.length ? `
    <section id="vs">
      <h2>Compared with similar shots</h2>
      ${t.vs_text.map(p => `<p>${inline(p)}</p>`).join('')}
      <ul class="cousins">
        ${t.cousins.map(c => {
          const parts = c.path.split('/').filter(Boolean);
          const key = `${parts[1]}/${parts[2]}`;
          const item = state.byPath.get(key);
          const thOrig = item ? item.thumb : '';
          const vdOrig = item ? item.video : '';
          const th = thOrig ? media(thOrig) : '';
          const vd = vdOrig ? media(vdOrig) : '';
          return `<li><a class="cousin" href="#/t/${key}" data-preview>
            <span class="cousin__media">${th ? `<img ${mediaAttrs(thOrig)} alt="${esc(c.title)}" loading="lazy">` : ''}${vd ? `<video ${mediaAttrs(vdOrig)} muted loop playsinline preload="none" data-preview-video></video>` : ''}</span>
            <span class="cousin__copy"><strong>${esc(c.title)}</strong><span>${esc(c.blurb)}</span></span>
          </a></li>`;
        }).join('')}
      </ul>
    </section>` : '';

  const scenes = t.scenes.length ? `
    <section id="examples-film">
      <h2>In film</h2>
      ${t.in_film_text.map(p => `<p>${inline(p)}</p>`).join('')}
      <ul class="scenes">
        ${t.scenes.map(s => {
          const img = media(s.image);
          return `<li class="scene">
            <span class="scene__img">${img ? `<img ${mediaAttrs(s.image)} alt="${esc(s.film)} ${esc(s.year)}" loading="lazy">` : ''}</span>
            <span class="scene__copy">
              <span class="scene__film">${esc(s.film)} <span>${esc(s.year)}</span></span>
              <span class="scene__note">${esc(s.note)}</span>
            </span>
          </li>`;
        }).join('')}
      </ul>
    </section>` : '';

  const promptSec = `
    <section id="prompt">
      <h2>Prompt it</h2>
      ${t.prompt_intro.map(p => `<p>${inline(p)}</p>`).join('')}
      ${t.prompt_example ? `<div class="prompt prompt--hero">
        <div class="prompt__bar"><span>Prompt example</span><span class="spacer"></span>
          <button class="icon-btn" data-copy="${esc(t.prompt_example)}">Copy</button></div>
        <pre class="prompt__body">${esc(t.prompt_example)}</pre>
      </div>` : ''}
    </section>`;

  const mistakes = t.mistakes.length ? `
    <section id="mistakes"><h2>What usually goes wrong</h2>${t.mistakes.map(p => `<p>${inline(p)}</p>`).join('')}</section>` : '';

  const faq = t.faq.length ? `
    <section id="faq"><h2>Questions</h2>
      <div class="qas">${t.faq.map((f, i) => `<details class="qa"${i === 0 ? ' open' : ''}><summary>${esc(f.q)}</summary><p>${inline(f.a)}</p></details>`).join('')}</div>
    </section>` : '';

  const related = t.related.length ? `
    <section id="related"><h2>Related techniques</h2>${wall(t.related.map(r => state.byPath.get(r.path.split('/').filter(Boolean).slice(1).join('/'))).filter(Boolean))}</section>` : '';

  const avail = {
    narrative: t.narrative.length, how: t.how.length, when: t.when.length,
    vs: t.cousins.length, 'examples-film': t.scenes.length, prompt: 1,
    mistakes: t.mistakes.length, faq: t.faq.length, related: t.related.length
  };
  $('#view').innerHTML = `
    ${topbar(`<a href="#/">Cinematic Bible</a><span>/</span><a href="#/c/${category}">${esc(cat ? cat.title : category)}</a><span>/</span><span>${esc(t.title)}</span>`,
      `<button class="icon-btn${isBookmarked(t.path) ? ' is-on' : ''}" id="bm-toggle" data-path="${esc(t.path)}" aria-pressed="${isBookmarked(t.path)}">${isBookmarked(t.path) ? '★ Saved' : '☆ Bookmark'}</button>`)}
    <div class="sheet">
      <div>
        <header class="sheet__head">
          <div class="sheet__title-row"><h1>${esc(t.title)}</h1></div>
          ${t.aliases.length ? `<div class="sheet__also">${t.aliases.map(a => `<span class="chip chip--alias">${esc(a)}</span>`).join('')}</div>` : ''}
          <p class="sheet__lede" id="definition">${inline(t.definition)}</p>
        </header>
        ${strip ? `<figure class="strip"><img ${mediaAttrs(t.assets.strip)} alt="${esc(t.title)} frames over time" loading="lazy"><figcaption>Frames over time</figcaption></figure>` : ''}
        <div class="copy-col">
          ${secHtml}
          ${cousins}
          ${scenes}
          ${promptSec}
          ${mistakes}
          ${faq}
          ${related}
          <nav class="pager">
            ${prev ? `<a href="#/t/${category}/${prev.slug}"><span>← Previous</span><strong>${esc(prev.title)}</strong></a>` : '<span></span>'}
            ${next ? `<a class="is-next" href="#/t/${category}/${next.slug}"><span>Next →</span><strong>${esc(next.title)}</strong></a>` : '<span></span>'}
          </nav>
        </div>
      </div>
      <aside class="rail">
        <div class="card">
          <div class="shot">
            <div class="shot__frame" id="shot-frame">
              ${video ? `<video ${mediaAttrs(t.assets.video_main)} muted loop playsinline autoplay preload="metadata"></video>` : `<img ${mediaAttrs(t.assets.thumb)} alt="${esc(t.title)}">`}
              <button class="shot__expand" data-lightbox="${esc(video || media(t.assets.thumb))}" data-lightbox-fallback="${esc(t.assets.video_main || t.assets.thumb)}" data-caption="${esc(t.title)}">Expand ⤢</button>
            </div>
            <div class="shot__meta">
              <span>${video ? 'Motion demo' : 'Still'}</span><span class="spacer"></span>
              ${video ? '<button class="shot__toggle" id="shot-toggle">Pause</button>' : ''}
            </div>
          </div>
        </div>
        <div class="card card__pad">
          <p class="card__label">Jump to</p>
          <div class="toc-list">
            ${[['narrative', 'Narrative'], ['how', 'How it works'], ['when', 'When to use'], ['vs', 'Compared'], ['examples-film', 'In film'], ['prompt', 'Prompt'], ['mistakes', 'Mistakes'], ['faq', 'Questions'], ['related', 'Related']]
              .filter(([id]) => avail[id])
              .map(([id, label]) => `<a href="#${id}" data-jump="${id}">${label}</a>`).join('')}
          </div>
        </div>
        ${t.prompt_example ? `<div class="card">
          <div class="prompt__bar"><span>Ready prompt</span><span class="spacer"></span>
            <button class="icon-btn" data-copy="${esc(t.prompt_example)}">Copy</button></div>
          <pre class="prompt__body">${esc(t.prompt_example)}</pre>
          ${t.prompt_video_link ? `<div class="prompt__foot"><a class="btn btn--ghost" href="https://melies.co${esc(t.prompt_video_link)}" target="_blank" rel="noopener">Run on Melies ↗</a></div>` : ''}
        </div>` : ''}
      </aside>
    </div>`;
  document.title = `${t.title} · Cinematic Bible`;
}

function viewAll() {
  const sorted = [...state.catalog].sort((a, b) => a.title.localeCompare(b.title));
  $('#view').innerHTML = `
    ${topbar('<a href="#/">Cinematic Bible</a><span>/</span><span>All techniques</span>')}
    <header class="page-head">
      <p class="eyebrow">Index</p>
      <h1>All ${sorted.length} techniques</h1>
      <p class="lede">Every entry in the bible, A–Z. Use the sidebar to filter by category, or press <kbd>/</kbd> to search.</p>
    </header>
    ${wall(sorted)}`;
}

function viewBookmarks() {
  const items = state.catalog.filter(t => isBookmarked(t.path));
  $('#view').innerHTML = `
    ${topbar('<a href="#/">Cinematic Bible</a><span>/</span><span>Bookmarks</span>')}
    <header class="page-head">
      <p class="eyebrow">Saved locally</p>
      <h1>Bookmarks</h1>
      <p class="lede">Stored in this browser only. Press <kbd>B</kbd> on any technique to toggle.</p>
    </header>
    ${items.length ? wall(items) : '<p class="empty">No bookmarks yet.</p>'}`;
}

function viewNotFound() {
  $('#view').innerHTML = `${topbar('<a href="#/">Cinematic Bible</a>')}<header class="page-head"><h1>Not found</h1><p class="lede">That entry doesn’t exist.</p></header>`;
}

/* ---------------- interactions ---------------- */

function bindPreviewHover(root = document) {
  $$('[data-preview]', root).forEach(el => {
    const v = $('[data-preview-video]', el);
    if (!v) return;
    const play = () => { el.classList.add('is-playing'); v.play().catch(() => {}); };
    const stop = () => { el.classList.remove('is-playing'); v.pause(); };
    el.addEventListener('mouseenter', play);
    el.addEventListener('mouseleave', stop);
    el.addEventListener('focus', play);
    el.addEventListener('blur', stop);
  });
}

function openLightbox(src, caption, original) {
  const lb = $('#lightbox');
  const stage = $('#lightbox-stage');
  const isVideo = /\.mp4(\?|$)/.test(src);
  const fb = original && media(original) !== src ? ` data-fallback="${esc(media(original))}"` : '';
  stage.innerHTML = isVideo
    ? `<video src="${esc(src)}"${fb} autoplay controls loop playsinline></video>`
    : `<img src="${esc(src)}" alt="${esc(caption || '')}"${fb}>`;
  lb.classList.add('is-open');
  document.body.classList.add('is-locked');
  $('#lightbox-cap').textContent = caption || '';
  $('.lightbox__close').focus();
}

function closeLightbox() {
  $('#lightbox-stage').innerHTML = '';
  $('#lightbox').classList.remove('is-open');
  document.body.classList.remove('is-locked');
}

/* search */
function search(query = '') {
  const q = query.trim().toLowerCase();
  if (!q) return state.catalog.slice(0, 12);
  const scored = [];
  for (const t of state.catalog) {
    const title = t.title.toLowerCase();
    let score = 0;
    if (title === q) score += 100;
    if (title.startsWith(q)) score += 60;
    if (title.includes(q)) score += 40;
    if (t.aliases.some(a => a.toLowerCase().includes(q))) score += 26;
    if (t.definition.toLowerCase().includes(q)) score += 10;
    if (t.category.includes(q)) score += 6;
    if (score) scored.push([score, t]);
  }
  return scored.sort((a, b) => b[0] - a[0] || a[1].title.localeCompare(b[1].title)).slice(0, 40).map(x => x[1]);
}

let searchSel = 0;
function renderResults(items) {
  const box = $('#results');
  if (!items.length) { box.innerHTML = '<p class="results__empty">No technique matches that.</p>'; return; }
  searchSel = Math.min(searchSel, items.length - 1);
  box.innerHTML = items.map((t, i) => `
    <div class="result${i === searchSel ? ' is-sel' : ''}" data-goto="${t.category}/${t.slug}" role="option" aria-selected="${i === searchSel}">
      <span class="result__title">${esc(t.title)}</span>
      <span class="result__cat">${esc(t.category)}</span>
      <span class="result__def">${esc(t.definition)}</span>
    </div>`).join('');
  const sel = $('.result.is-sel', box);
  if (sel) sel.scrollIntoView({ block: 'nearest' });
}

function openSearch() {
  $('#overlay').classList.add('is-open');
  document.body.classList.add('is-locked');
  const input = $('#search-input');
  input.value = '';
  searchSel = 0;
  renderResults(search());
  input.focus();
}

function closeSearch() {
  $('#overlay').classList.remove('is-open');
  document.body.classList.remove('is-locked');
}

function currentResults() { return $$('.result', $('#results')); }

/* ---------------- router ---------------- */

async function route() {
  const hash = location.hash.replace(/^#\/?/, '');
  const [head, a, b] = hash.split('/');
  window.scrollTo({ top: 0 });
  renderSidebar('__all');

  if (!hash) { renderSidebar(''); viewHome(); }
  else if (head === 'c' && a) { renderSidebar(a); viewCategory(a); }
  else if (head === 't' && a && b) { renderSidebar(a); await viewTechnique(a, b); }
  else if (head === 'all') { renderSidebar('__all'); viewAll(); }
  else if (head === 'bookmarks') { renderSidebar('__bm'); viewBookmarks(); }
  else viewNotFound();

  afterRender();
}

function afterRender() {
  bindPreviewHover();
  if ($('#view .hero')) document.title = 'Cinematic Bible · cinematography, lighting and prompts';
  closeLightbox();
}

/* ---------------- boot ---------------- */

async function boot() {
  await loadB2Token();
  await loadData();
  renderSidebar('');

  window.addEventListener('hashchange', route);
  await route();

  /* search overlay */
  document.addEventListener('click', e => {
    if (e.target.closest('[data-open-search]')) return openSearch();
    if (e.target.closest('.overlay') && !e.target.closest('.overlay__panel')) return closeSearch();
    if (e.target.closest('[data-copy]')) {
      const text = e.target.closest('[data-copy]').dataset.copy;
      navigator.clipboard.writeText(text).then(() => {
        const el = e.target.closest('[data-copy]');
        const old = el.textContent;
        el.textContent = 'Copied ✓';
        setTimeout(() => { el.textContent = old; }, 1400);
      });
      return;
    }
    if (e.target.closest('[data-lightbox]')) {
      const el = e.target.closest('[data-lightbox]');
      return openLightbox(el.dataset.lightbox, el.dataset.caption, el.dataset.lightboxFallback);
    }
    if (e.target.closest('.lightbox__close') || e.target.id === 'lightbox') return closeLightbox();
    const jump = e.target.closest('[data-jump]');
    if (jump) {
      e.preventDefault();
      const target = document.getElementById(jump.dataset.jump);
      if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }
    const go = e.target.closest('[data-goto]');
    if (go) { closeSearch(); location.hash = `#/t/${go.dataset.goto}`; return; }
    const bm = e.target.closest('#bm-toggle');
    if (bm) {
      const path = bm.dataset.path;
      if (state.bookmarks.has(path)) state.bookmarks.delete(path); else state.bookmarks.add(path);
      saveBookmarks();
      bm.classList.toggle('is-on', isBookmarked(path));
      bm.setAttribute('aria-pressed', String(isBookmarked(path)));
      bm.textContent = isBookmarked(path) ? '★ Saved' : '☆ Bookmark';
      updateBookmarkCount();
      return;
    }
    const st = e.target.closest('#shot-toggle');
    if (st) {
      const v = $('#shot-frame video');
      if (v) { if (v.paused) { v.play(); st.textContent = 'Pause'; } else { v.pause(); st.textContent = 'Play'; } }
      return;
    }
    const navToggle = e.target.closest('#nav-toggle');
    if (navToggle) return $('.sidebar').classList.toggle('is-open');
  });

  document.addEventListener('input', e => {
    if (e.target.id === 'search-input') { searchSel = 0; renderResults(search(e.target.value)); }
  });

  document.addEventListener('keydown', e => {
    const typing = /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName);
    if (e.key === '/' && !typing) { e.preventDefault(); return openSearch(); }
    if (e.key === 'Escape') { closeSearch(); closeLightbox(); return; }
    if ($('#overlay').classList.contains('is-open')) {
      const items = currentResults();
      if (e.key === 'ArrowDown') { e.preventDefault(); searchSel = Math.min(searchSel + 1, items.length - 1); renderResults(search($('#search-input').value)); }
      if (e.key === 'ArrowUp') { e.preventDefault(); searchSel = Math.max(searchSel - 1, 0); renderResults(search($('#search-input').value)); }
      if (e.key === 'Enter') { const sel = items[searchSel]; if (sel) { closeSearch(); location.hash = `#/t/${sel.dataset.goto}`; } }
      return;
    }
    if (typing) return;
    const m = location.hash.match(/^#\/t\/([^/]+)\/([^/]+)$/);
    if (!m) return;
    const siblings = inCategory({ category: m[1] });
    const i = siblings.findIndex(x => x.slug === m[2]);
    if (e.key === 'ArrowRight' && siblings[i + 1]) location.hash = `#/t/${m[1]}/${siblings[i + 1].slug}`;
    if (e.key === 'ArrowLeft' && siblings[i - 1]) location.hash = `#/t/${m[1]}/${siblings[i - 1].slug}`;
    if (e.key.toLowerCase() === 'b') {
      const t = siblings[i];
      if (!t) return;
      if (state.bookmarks.has(t.path)) state.bookmarks.delete(t.path); else state.bookmarks.add(t.path);
      saveBookmarks(); updateBookmarkCount();
      const bm = $('#bm-toggle');
      if (bm) { const on = isBookmarked(t.path); bm.classList.toggle('is-on', on); bm.textContent = on ? '★ Saved' : '☆ Bookmark'; }
    }
  });

  /* sticky topbar border + active TOC */
  const obs = new IntersectionObserver(es => {
    es.forEach(en => {
      if (en.isIntersecting) {
        $$('.toc-list a').forEach(a => a.classList.toggle('is-active', a.dataset.jump === en.target.id));
      }
    });
  }, { rootMargin: '-110px 0px -70% 0px' });
  const watch = () => { $$('.copy-col section[id]').forEach(s => obs.observe(s)); };
  new MutationObserver(watch).observe($('#view'), { childList: true });
  watch();

  window.addEventListener('scroll', () => {
    const bar = $('.topbar');
    if (bar) bar.classList.toggle('is-stuck', window.scrollY > 8);
  }, { passive: true });

  /* one-shot fallback: a private bucket needs a live token, so any failing asset (expired
     token, missing object, throttling) silently switches that element to the source CDN.
     'error' does not bubble, hence the capture phase. */
  document.addEventListener('error', e => {
    const el = e.target;
    if (!el || !el.dataset || !el.dataset.fallback) return;
    const fb = el.dataset.fallback;
    el.removeAttribute('data-fallback');
    if (el.tagName === 'VIDEO') { el.src = fb; el.load(); el.play?.().catch(() => {}); }
    else el.src = fb;
  }, true);

  document.body.style.visibility = 'visible';
}

/** Load the signed-download token for 'b2' mode. Any failure (missing file, expired, bad JSON)
    drops the whole viewer back to hot-linking the source CDN rather than showing broken media. */
async function loadB2Token() {
  if (CFG.assetMode !== 'b2') return;
  try {
    const res = await fetch(`${CFG.tokenUrl}?t=${Date.now()}`, { cache: 'no-store' });
    if (!res.ok) throw new Error(`b2 token: HTTP ${res.status}`);
    const t = await res.json();
    if (!t.token || !t.bucket || !t.downloadUrl) throw new Error('b2 token: incomplete');
    if (t.expiresAt && Date.now() > t.expiresAt) throw new Error('b2 token: expired');
    CFG._b2 = t;
    const days = t.expiresAt ? (t.expiresAt - Date.now()) / 86400000 : null;
    if (days !== null && days < 2) console.warn(`b2 token expires in ${days.toFixed(1)} days`);
  } catch (err) {
    console.warn(`${err.message} → falling back to ${CFG.remoteBase}`);
    CFG.assetMode = 'remote';
  }
}

boot().catch(err => {
  console.error(err);
  $('#view').innerHTML = `<div class="notice">Failed to load data: ${esc(err.message)}</div>`;
});
