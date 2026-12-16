/* Front tier for twin dashboards, template v3 (2026-12-02; v2 2026-11-30).
   Primary views ahead of the engine: Thesis (headline tiles, value distribution, tornado, debates),
   Valuation (v3, MP003): when a page carries the `price28` dataset, Thesis leads with the end-2027 price (FY28 earnings x a
   forward multiple: price28, price28_dist, price28_tornado, street) and the DCF tiles, value distribution and tornado move to a
   Valuation tab. Pages without price28 are unchanged.
   Scenarios (whatif.js), Next print (range strips, last-print miss). Engine tabs stay reachable from one menu.
   Builds its own sections at load, so the page only needs <section id="debates|whatif|printsetup"> shells.
   Reads datasets: headline, value_dist, tornado, debates, printsetup, miss. Every number is marked (data-source / -field / -row). */
(() => {
  const C = dash.colors;
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  // Dollar and count levels are stored in $mm / mm but shown as $bn, $m or m; the page check reads the shown figure in whole
  // units, so those cells are marked against <source>_abs: the same rows with level fields in whole dollars and units (2026-12-07).
  const ABS = { usd_mm: 1e6, count_mm: 1e6, mm: 1e6, people_mm: 1e6 };
  const ABS_SRC = ['price28', 'debates', 'street', 'printsetup', 'miss'];
  const ABS_F = ['value', 'p10', 'p50', 'p90', 'street', 'p10_scaled', 'p90_scaled', 'frozen_p50', 'guide_lo', 'guide_hi', 'frozen', 'actual', 'contribution'];
  const uOf = (src, r, f) => (src === 'miss' && f !== 'contribution' ? r.value_unit : r.unit);
  const absOf = (src, f, r) => (r && ABS_SRC.includes(src) && ABS_F.includes(f) && ABS[uOf(src, r, f)] ? src + '_abs' : src);
  const rowsOf = (src) => { const d = dash.data(src); return d && d.status === 'ok' ? d.data : []; };
  if (dash.calc) ABS_SRC.forEach((s) => { try { dash.calc(s + '_abs', {
    inputs: [s], title: s + ' in whole units',
    description: 'The ' + s + ' dataset with dollar and count levels in whole dollars and whole units ($mm and mm times 1,000,000); other fields unchanged.',
    fn: (rows) => (rows || []).map((r) => { const o = { ...r }; ABS_F.forEach((f) => { const k = ABS[uOf(s, r, f)]; if (k && o[f] != null && o[f] !== '' && isFinite(+o[f])) o[f] = +o[f] * k; }); return o; }),
  }); } catch (e) { console.error('front tier calc ' + s, e); } });
  const mark = (e, src, field, row) => { e.dataset.source = absOf(src, field, row != null ? rowsOf(src)[row] : null); e.dataset.field = field; if (row != null) e.dataset.row = String(row); return e; };
  const markW = (e, src, field, key) => { e.dataset.source = absOf(src, field, rowsOf(src).find((r) => r.key === key)); e.dataset.field = field; e.dataset.where = 'key=' + encodeURIComponent(key); return e; };
  const num = (v, unit) => {
    if (v == null || v === '' || !isFinite(+v)) return '—';
    v = +v;
    if (unit === 'usd_mm') return (v < 0 ? '−' : '') + (Math.abs(v) >= 1000 ? '$' + (Math.abs(v) / 1000).toLocaleString(undefined, { maximumFractionDigits: 1 }) + 'bn' : '$' + Math.abs(v).toLocaleString(undefined, { maximumFractionDigits: 0 }) + 'm');
    if (unit === 'usd') return '$' + v.toLocaleString(undefined, { maximumFractionDigits: Math.abs(v) >= 100 ? 0 : 2 });
    if (unit === 'pct' || unit === 'share' || unit === 'ratio') return (100 * v).toLocaleString(undefined, { maximumFractionDigits: 1 }) + '%';
    if (unit === 'pct_signed') return (v >= 0 ? '+' : '−') + Math.abs(100 * v).toFixed(1) + '%';
    if (unit === 'log') return (v >= 0 ? '+' : '') + (100 * v).toFixed(2) + '%';
    if (unit === 'mm' || unit === 'count_mm' || unit === 'people_mm') return v.toLocaleString(undefined, { maximumFractionDigits: Math.abs(v) < 100 ? 2 : 0 }) + 'm';
    if (unit === 'usd_per_mille') return '$' + v.toFixed(2);
    return v.toLocaleString(undefined, { maximumFractionDigits: 2 });
  };
  const placeholder = (s) => typeof s === 'string' && s.indexOf('<<THOMAS') === 0;
  const ok = (d) => d && d.status === 'ok';
  const ord = (n) => n + ((n % 100 >= 11 && n % 100 <= 13) ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' }[n % 10] || 'th'));
  const PRIMARY = ['debates', 'valuation', 'multiple', 'whatif', 'printsetup'];
  window.twfNum = num;

  // ---------- styles (scoped to .twf-) ----------
  const css = `
.twf-hidden { display: none !important; }
.twf-engine { margin-left: auto; align-self: center; }
.twf-engine.is-on { border-color: var(--color-fg); color: var(--color-fg); }
.twf-tiles { display: grid; gap: var(--cds-gap-md); grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr)); }
.twf-tile { background: var(--color-panel); border: 1px solid var(--color-border-line); border-radius: var(--cds-radius); padding: var(--cds-pad-md) var(--cds-pad-lg); display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.twf-tile .l { font-size: var(--cds-font-size-caption); color: var(--color-fg-muted); }
.twf-tile .v { font-family: var(--font-anthropic-serif); font-size: var(--cds-font-size-title); font-variant-numeric: tabular-nums; line-height: 1.15; }
.twf-tile .n { font-size: var(--cds-font-size-caption); color: var(--color-fg-muted); font-variant-numeric: tabular-nums; }
.twf-two { display: grid; gap: var(--cds-gap-md); grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr)); }
.twf-debates { display: grid; gap: var(--cds-gap-md); grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr)); }
.twf-deb { gap: var(--cds-gap-xs); }
.twf-deb h3 { font-size: var(--cds-font-size-body); }
.twf-big { display: flex; align-items: baseline; gap: var(--cds-gap-sm); flex-wrap: wrap; }
.twf-big .v { font-family: var(--font-anthropic-serif); font-size: var(--cds-font-size-heading); font-variant-numeric: tabular-nums; }
.twf-big .l { font-size: var(--cds-font-size-caption); color: var(--color-fg-muted); }
.twf-street { font-size: var(--cds-font-size-caption); color: var(--color-fg-muted); font-variant-numeric: tabular-nums; }
.twf-view { margin: 0; font-size: var(--cds-font-size-caption); }
.twf-deb details { font-size: var(--cds-font-size-caption); }
.twf-deb summary { cursor: pointer; color: var(--color-fg-muted); }
.twf-link { appearance: none; background: none; border: 0; padding: 0; font: inherit; font-size: var(--cds-font-size-caption); color: var(--color-fg); text-decoration: underline; cursor: pointer; width: fit-content; }
.twf-foot { border-top: 1px solid var(--color-border-line); padding-top: var(--cds-gap-sm); }
.twf-strips { display: flex; flex-direction: column; gap: 2px; }
.twf-strip { display: grid; grid-template-columns: minmax(8rem, 13rem) minmax(0, 1fr) 7rem; gap: var(--cds-gap-sm); align-items: center; font-size: var(--cds-font-size-caption); border-bottom: 1px solid var(--color-border-line); padding: 4px 0; }
.twf-strip .m { text-align: right; font-variant-numeric: tabular-nums; }
.twf-strip svg { display: block; width: 100%; height: 34px; }
.twf-slider { display: grid; grid-template-columns: minmax(9rem, 14rem) minmax(0, 1fr) 4rem; gap: var(--cds-gap-sm); align-items: center; font-size: var(--cds-font-size-caption); }
.twf-slider input { width: 100%; }
.twf-slider output { text-align: right; font-variant-numeric: tabular-nums; }
@media (max-width: 560px) { .twf-strip { grid-template-columns: 1fr; } .twf-strip .m { text-align: left; } .twf-slider { grid-template-columns: 1fr 4rem; } .twf-slider label { grid-column: 1 / -1; } }
`;
  const root = document.querySelector('.tw') || document.body;
  const st = el('style'); st.textContent = css; root.prepend(st);

  // ---------- navigation: three primary views + engine menu ----------
  function nav() {
    const navEl = document.querySelector('.tw-tabs'); if (!navEl || navEl.dataset.twf) return; navEl.dataset.twf = '1';
    const names = { debates: 'Thesis', whatif: 'Scenarios' };
    if (!document.getElementById('tab-valuation')) {
      const vb = el('button', 'tw-tab', 'Valuation'); vb.id = 'tab-valuation'; vb.type = 'button'; vb.setAttribute('role', 'tab'); vb.dataset.page = 'valuation'; vb.setAttribute('aria-selected', 'false'); vb.hidden = true;
      const tb = document.getElementById('tab-debates'); if (tb) tb.after(vb); else navEl.prepend(vb);
      vb.addEventListener('click', () => {
        document.querySelectorAll('.tw-tab').forEach((t) => t.setAttribute('aria-selected', String(t === vb)));
        document.querySelectorAll('.tw-page').forEach((p) => { p.hidden = p.id !== 'valuation'; });
        if (dash.setLink) dash.setLink('valuation'); window.twActive = 'valuation'; window.dispatchEvent(new Event('tw-show'));
      });
      window.addEventListener('tw-show', () => vb.setAttribute('aria-selected', String(window.twActive === 'valuation')));
      if (location.hash === '#valuation') setTimeout(() => vb.click(), 0);
    }
    Object.keys(names).forEach((p) => { const b = document.getElementById('tab-' + p); if (b) b.textContent = names[p]; });
    const eng = [...navEl.querySelectorAll('.tw-tab')].filter((b) => !PRIMARY.includes(b.dataset.page));
    eng.forEach((b) => b.classList.add('twf-hidden'));
    const sel = el('select', 'tw-sel twf-engine'); sel.id = 'twf-engine'; sel.setAttribute('aria-label', 'Engine views');
    sel.append(new Option('Engine: every model view…', ''), ...eng.map((b) => new Option(b.textContent.trim(), b.dataset.page)));
    sel.addEventListener('change', () => { const b = eng.find((x) => x.dataset.page === sel.value); if (b) b.click(); });
    const slot = document.getElementById('tw-engine-slot') || document.getElementById('tw-engine-label');
    if (slot) slot.replaceWith(sel); else navEl.append(sel);
    const sync = () => { const a = window.twActive; sel.value = PRIMARY.includes(a) ? '' : a; sel.classList.toggle('is-on', !PRIMARY.includes(a)); };
    window.addEventListener('tw-show', sync); sync();
  }
  window.twfOpen = (page) => { const b = document.getElementById('tab-' + page) || [...document.querySelectorAll('.tw-tab')].find((x) => x.textContent.trim() === page); if (b) b.click(); };

  // ---------- page shells ----------
  const card = (id, title, note, body) => { const c = el('div', 'tw-card'); if (id) c.id = id; if (title) c.append(el('h2', null, title)); if (note) c.append(el('p', 'tw-note', note)); body.forEach((b) => c.append(b)); return c; };
  function shells() {
    const th = document.getElementById('debates');
    if (th && !th.dataset.twf) {
      th.dataset.twf = '1';
      const stance = el('p', 'tw-take'); stance.id = 'db-stance'; stance.textContent = '—';
      const tiles = el('div', 'twf-tiles'); tiles.id = 'hl-tiles'; tiles.dataset.source = 'headline';
      const vd = el('div', 'tw-chart'); vd.id = 'vd-chart'; vd.dataset.source = 'value_dist headline';
      const tor = el('div', 'tw-chart'); tor.id = 'tor-chart'; tor.dataset.source = 'tornado';
      const deb = el('div', 'twf-debates'); deb.id = 'db-list'; deb.dataset.source = 'debates';
      const foot = el('p', 'tw-note twf-foot'); foot.id = 'twf-prov';
      const two = el('div', 'twf-two');
      two.append(
        card('vd-card', 'Value per share across simulated paths', 'Free cash flow less stock comp, discounted, plus a terminal value, on each simulated path. The solid line is today\'s price; dashes mark the 10th, 50th and 90th percentiles. Paths worth more than the price are coloured.', [vd]),
        card('tor-card', 'What moves value per share', 'Median value on the paths where each driver sits in its lowest fifth and in its highest fifth. This reads the twin as it stands, drivers moving together; Scenarios moves one driver with the rest held, so the two can differ.', [tor]));
      const dh = el('h2', 'tw-sim-title', 'The debates'); dh.id = 'db-head';
      const ptiles = el('div', 'twf-tiles'); ptiles.id = 'pt-tiles'; ptiles.dataset.source = 'price28';
      const pd = el('div', 'tw-chart'); pd.id = 'pd-chart-tier'; pd.dataset.source = 'price28_dist price28';
      const ptor = el('div', 'tw-chart'); ptor.id = 'ptor-chart'; ptor.dataset.source = 'price28_tornado';
      const sc = el('table', 'tw-table'); sc.id = 'sc-table'; sc.dataset.source = 'street';
      const scbox = el('div', 'tw-table-box'); scbox.append(sc);
      const ptwo = el('div', 'twf-two'); ptwo.id = 'pt-two';
      ptwo.append(
        card('pd-card', 'End-2027 price across simulated paths', 'FY28 earnings on each simulated path times a forward multiple drawn from the stock\'s own range. The solid line is today\'s price; dashes mark the 10th, 50th and 90th percentiles. Paths above the price are coloured.', [pd]),
        card('ptor-card', 'What moves the end-2027 price', 'Median end-2027 price on the paths where each driver sits in its lowest fifth and in its highest fifth, drivers moving together.', [ptor]));
      const sccard = card('sc-card', 'Twin against the Street', 'Twin median and 80% range against the latest consensus, same basis. The gap is where the thesis lives.', [scbox]);
      const pblock = el('div'); pblock.id = 'pt-block'; pblock.hidden = true; pblock.style.display = 'contents';
      pblock.append(ptiles, ptwo, sccard);
      th.replaceChildren(stance, pblock, tiles, two, dh, deb, foot);
      two.id = 'vd-two';
      const va = document.getElementById('valuation') || (() => { const s_ = el('section', 'tw-page'); s_.id = 'valuation'; s_.setAttribute('role', 'tabpanel'); s_.setAttribute('aria-labelledby', 'tab-valuation'); s_.hidden = true; th.after(s_); return s_; })();
      if (!va.dataset.twf) { va.dataset.twf = '1'; va.append(el('p', 'tw-note', 'The long-horizon view: free cash flow less stock comp on each simulated path to 2035, discounted, plus a terminal value. It rests on assumptions far beyond the forecast window, so the Thesis leads with the end-2027 price instead.')); }
    }
    const pr = document.getElementById('printsetup');
    if (pr && !pr.dataset.twf) {
      pr.dataset.twf = '1';
      const strips = el('div', 'twf-strips'); strips.id = 'ps-strips'; strips.dataset.source = 'printsetup';
      const lg = el('div', 'tw-legend'); lg.id = 'ps-legend';
      const note = el('p', 'tw-note'); note.id = 'ps-note';
      const ms = el('table', 'tw-table'); ms.id = 'ms-table'; ms.dataset.source = 'miss';
      const mh = el('thead'); const mr = el('tr'); ['Identity', 'Driver', 'Twin (frozen)', 'Reported', 'Contribution'].forEach((h, i) => mr.append(el('th', i > 1 ? 'num' : null, h))); mh.append(mr); ms.append(mh, el('tbody'));
      const mbox = el('div', 'tw-table-box'); mbox.append(ms);
      const bt = el('button', 'twf-link', 'Every past nowcast against the print: Backtest →'); bt.type = 'button'; bt.addEventListener('click', () => window.twfOpen('backtest'));
      const h = el('h2'); h.id = 'ps-title'; h.textContent = 'Next print';
      pr.replaceChildren(card('ps-card', null, null, [h, note, lg, strips]),
        card('ms-card', 'Where the last print missed', 'The forecast frozen before the last release against the reported quarter, split exactly through the reported identities (twin minus reported).', [mbox, bt]));
    }
  }

  // ---------- v3: end-2027 price leads; DCF to the Valuation tab ----------
  function arrange() {
    const d = dash.data('price28'); const blk = document.getElementById('pt-block'); if (!blk) return;
    if (!ok(d) || blk.dataset.on) return;
    blk.dataset.on = '1'; blk.hidden = false;
    const va = document.getElementById('valuation'), vb = document.getElementById('tab-valuation');
    ['hl-tiles', 'vd-two'].forEach((id) => { const n = document.getElementById(id); if (n && va) va.append(n); });
    if (vb) vb.hidden = false;
  }
  const isOn = (box) => box && !box.closest('[hidden]');
  function drawPriceTiles() {
    const box = document.getElementById('pt-tiles'); const d = dash.data('price28'); if (!box) return;
    if (d.status === 'error') return tw.fail(box);
    if (!ok(d)) return;
    box.replaceChildren(...d.data.filter((r) => r.tile).map((r) => {
      const t = el('div', 'twf-tile'); t.id = 'pt-' + r.key;
      t.append(el('span', 'l', r.label), markW(el('span', 'v', r.value_text || num(r.value, r.unit)), 'price28', 'value', r.key), el('span', 'n', r.note || ''));
      return t;
    }));
  }
  function drawStreet() {
    const tb = document.getElementById('sc-table'); const d = dash.data('street'); if (!tb) return;
    const c = document.getElementById('sc-card');
    if (!d || d.status === 'missing') { if (c) c.hidden = true; return; }
    if (d.status === 'error') return tw.fail(tb);
    if (!ok(d)) return;
    const hd = el('thead'); const hr = el('tr'); ['Line', 'Period', 'Twin p10', 'Twin median', 'Twin p90', 'Street', 'Twin vs Street'].forEach((h, i) => hr.append(el('th', i > 1 ? 'num' : null, h))); hd.append(hr);
    const bd = el('tbody');
    d.data.forEach((r, i) => {
      const tr = el('tr'); const gap = r.street != null && r.p50 != null && r.street !== 0 ? r.p50 / r.street - 1 : null;
      tr.append(el('td', null, r.label), el('td', null, r.period), mark(el('td', 'num', num(r.p10, r.unit)), 'street', 'p10', i), mark(el('td', 'num', num(r.p50, r.unit)), 'street', 'p50', i), mark(el('td', 'num', num(r.p90, r.unit)), 'street', 'p90', i),
        mark(el('td', 'num', r.street == null ? '—' : num(r.street, r.unit)), 'street', 'street', i), el('td', 'num' + (gap == null ? ' tw-note' : gap < 0 ? ' bad' : ' good'), gap == null ? '—' : (gap >= 0 ? '+' : '') + (100 * gap).toFixed(1) + '%'));
      if (r.source) tr.title = r.source;
      bd.append(tr);
    });
    tb.replaceChildren(hd, bd);
  }

  // ---------- Thesis ----------
  function drawStance() {
    const d = dash.data('debates'); const s = document.getElementById('db-stance'); if (!s || !ok(d)) return;
    const head = d.data.find((r) => r.kind === 'stance'); if (!head) return;
    s.replaceChildren(el('b', null, head.stance + '. '), el('span', placeholder(head.text) ? 'warn' : null, placeholder(head.text) ? 'Thesis to be written by Thomas.' : head.text));
  }
  function drawTiles() {
    const box = document.getElementById('hl-tiles'); const d = dash.data('headline'); if (!box) return;
    if (d.status === 'error') return tw.fail(box);
    if (!ok(d)) return;
    const by = Object.fromEntries(d.data.map((r) => [r.key, r]));
    const tile = (key, sub) => {
      const r = by[key]; if (!r) return null;
      const t = el('div', 'twf-tile'); t.id = 'hl-' + key;
      t.append(el('span', 'l', r.label), markW(el('span', 'v', num(r.value, r.unit)), 'headline', 'value', key), el('span', 'n', sub != null ? sub : r.note));
      return t;
    };
    if (!by.value_p50) {                 // twins without a valuation layer: every headline row in order
      box.replaceChildren(...d.data.filter((r) => r.key !== 'provenance').map((r) => tile(r.key)).filter(Boolean));
    } else {
    const p = by.price_pctile;
    box.replaceChildren(...[tile('value_p50'), tile('price', p ? (r => r.note)(by.price) + ' · ' + ord(Math.round(100 * p.value)) + ' percentile of the twin' : null), tile('p_above', 'share of simulated paths worth more than the price'), tile('implied_wacc')].filter(Boolean));
    }
    const pv = by.provenance; const f = document.getElementById('twf-prov'); if (f && pv) f.textContent = 'Source: ' + pv.note + '. Positions are Thomas\'s; every figure is the twin\'s or the Street\'s, with its source.';
  }
  function drawValueDist(o) {
    o = o || { box: 'vd-chart', card: 'vd-card', ds: 'value_dist', hd: 'headline', k: ['value_p10', 'value_p50', 'value_p90'] };
    const box = document.getElementById(o.box); const d = dash.data(o.ds), h = dash.data(o.hd); if (!box) return;
    if (!d || d.status === 'missing' || (ok(h) && !h.data.some((r) => r.key === o.k[1]))) { const c = document.getElementById(o.card); if (c) c.hidden = true; return; }
    if (d.status === 'error') return tw.fail(box);
    if (!ok(d) || !d.data.length || !isOn(box)) return;
    box.replaceChildren();
    const rows = d.data, price = +rows[0].price, total = d3.sum(rows, (r) => r.n);
    const q = ok(h) ? Object.fromEntries(h.data.map((r) => [r.key, r.value])) : {};
    const W = Math.max(280, box.clientWidth), H = 240, mB = 24;
    const x = d3.scaleLinear([Math.min(d3.min(rows, (r) => r.x0), price * 0.95), Math.max(d3.max(rows, (r) => r.x1), price * 1.05)], [8, W - 10]);
    const y = d3.scaleLinear([0, d3.max(rows, (r) => r.n)], [H - mB, 18]);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    svg.append('g').selectAll('text').data(x.ticks(Math.max(3, Math.floor(W / 90)))).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => '$' + d3.format(',.0f')(v));
    const t = tw.tip(box);
    svg.append('g').selectAll('rect').data(rows).join('rect').attr('x', (r) => x(r.x0) + 0.5).attr('width', (r) => Math.max(1, x(r.x1) - x(r.x0) - 1)).attr('y', (r) => y(r.n)).attr('height', (r) => y(0) - y(r.n)).attr('rx', 1.5)
      .attr('fill', (r) => (r.x0 >= price ? C[0] : 'var(--cds-chart-muted)')).attr('fill-opacity', (r) => (r.x0 >= price ? 0.85 : 0.6))
      .on('mousemove', (ev, r) => { t.replaceChildren(el('div', 'k', '$' + d3.format(',.0f')(r.x0) + ' – $' + d3.format(',.0f')(r.x1)), el('div', null, d3.format('.1%')(r.n / total) + ' of paths')); const rc = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rc.left, ev.clientY - rc.top); })
      .on('mouseleave', () => { t.hidden = true; });
    [[o.k[0], 'p10'], [o.k[1], 'median'], [o.k[2], 'p90']].forEach(([k, lab]) => { if (q[k] == null) return; const xx = x(q[k]); svg.append('line').attr('x1', xx).attr('x2', xx).attr('y1', 14).attr('y2', H - mB).attr('stroke', 'var(--color-fg-muted)').attr('stroke-dasharray', '3 3'); svg.append('text').attr('x', xx).attr('y', 11).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text(lab); });
    const px = x(price);
    svg.append('line').attr('x1', px).attr('x2', px).attr('y1', 14).attr('y2', H - mB).attr('stroke', 'var(--color-fg)').attr('stroke-width', 2);
    svg.append('text').attr('x', px + 5).attr('y', 30).attr('font-size', 11).attr('fill', 'var(--color-fg)').text('price $' + d3.format(',.0f')(price));
  }
  function drawTornado(o) {
    o = o || { box: 'tor-chart', card: 'tor-card', ds: 'tornado' };
    const box = document.getElementById(o.box); const d = dash.data(o.ds); if (!box) return;
    if (!d || d.status === 'missing') { const c = document.getElementById(o.card); if (c && o.ds !== 'tornado') c.hidden = true; return; }
    if (d.status === 'error') return tw.fail(box);
    if (!ok(d) || !d.data.length || !isOn(box)) return;
    box.replaceChildren();
    const rows = d.data.map((r, i) => ({ ...r, i })).sort((a, b) => Math.abs(b.high - b.low) - Math.abs(a.high - a.low));
    const base = +rows[0].base;
    const U = rows[0].unit, fm = U ? (v) => num(v, U) : (v) => '$' + d3.format(',.0f')(v);
    if (rows[0].output) { const c = document.getElementById(o.card); if (c && o.ds === 'tornado' && !c.dataset.twfo) { c.dataset.twfo = '1'; c.querySelector('h2').textContent = 'What moves ' + rows[0].output; c.querySelector('.tw-note').textContent = 'Median ' + rows[0].output + ' on the paths where each driver sits in its lowest fifth and in its highest fifth. This reads the twin as it stands, drivers moving together; Scenarios moves one driver with the rest held, so the two can differ.'; } }
    const W = Math.max(300, box.clientWidth), RH = 26, H = rows.length * RH + 24, lw = Math.min(W * 0.36, 190);
    const lo = d3.min(rows, (r) => Math.min(r.low, r.high, base)), hi = d3.max(rows, (r) => Math.max(r.low, r.high, base));
    const x = d3.scaleLinear([lo, hi], [lw + 44, W - 44]);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    svg.append('line').attr('x1', x(base)).attr('x2', x(base)).attr('y1', 16).attr('y2', H - 2).attr('stroke', 'var(--cds-chart-axis)');
    svg.append('text').attr('x', x(base)).attr('y', 11).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text('median ' + fm(base));
    const t = tw.tip(box);
    const g = svg.selectAll('g.r').data(rows).join('g').attr('transform', (r, i) => `translate(0,${20 + i * RH})`);
    g.append('text').attr('x', lw).attr('y', RH / 2).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 12).attr('fill', 'var(--color-fg)').text((r) => (r.label.length > 28 ? r.label.slice(0, 27) + '…' : r.label));
    g.append('rect').attr('x', (r) => x(Math.min(r.low, base))).attr('width', (r) => Math.abs(x(r.low) - x(base))).attr('y', 4).attr('height', RH - 10).attr('rx', 3).attr('fill', C[1]).attr('fill-opacity', 0.75);
    g.append('rect').attr('x', (r) => x(Math.min(r.high, base))).attr('width', (r) => Math.abs(x(r.high) - x(base))).attr('y', 4).attr('height', RH - 10).attr('rx', 3).attr('fill', C[0]).attr('fill-opacity', 0.85);
    g.append('text').attr('x', (r) => x(Math.min(r.low, r.high)) - 4).attr('y', RH / 2).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((r) => fm(Math.min(r.low, r.high)));
    g.append('text').attr('x', (r) => x(Math.max(r.low, r.high)) + 4).attr('y', RH / 2).attr('dy', '0.32em').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((r) => fm(Math.max(r.low, r.high)));
    g.append('rect').attr('x', 0).attr('width', W).attr('height', RH).attr('fill', 'transparent')
      .on('mousemove', (ev, r) => { t.replaceChildren(el('div', 'k', r.label), el('div', null, 'Driver in its lowest fifth: ' + fm(r.low)), el('div', null, 'In its highest fifth: ' + fm(r.high)), el('div', 'k', 'explains ' + d3.format('.0%')(r.S) + ' of the spread on its own')); const rc = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rc.left, ev.clientY - rc.top); })
      .on('mouseleave', () => { t.hidden = true; });
    const lg = el('div', 'tw-legend');
    [[C[1], 'driver in its lowest fifth'], [C[0], 'driver in its highest fifth']].forEach(([c, n]) => { const s = el('span'); const w = el('i', 'tw-sw'); w.style.background = c; s.append(w, n); lg.append(s); });
    box.append(lg);
  }
  function drawDebates() {
    const box = document.getElementById('db-list'); if (!box) return;
    const d = dash.data('debates');
    if (d.status === 'error') return tw.fail(box);
    if (!ok(d)) return;
    box.replaceChildren();
    const byId = {};
    d.data.map((r, i) => ({ r, i })).filter((x) => x.r.kind === 'debate').forEach((x) => { (byId[x.r.debate] = byId[x.r.debate] || []).push(x); });
    Object.keys(byId).forEach((id) => {
      const rows = byId[id], first = rows[0].r;
      const c = el('article', 'tw-card twf-deb'); c.id = 'db-' + id;
      c.append(el('h3', null, first.title), el('p', 'tw-note', first.question));
      const tw0 = rows.find((x) => x.r.metric && x.r.side !== 'street'), st0 = rows.find((x) => x.r.metric && x.r.side === 'street');
      if (tw0) { const b = el('div', 'twf-big'); b.append(mark(el('span', 'v', tw0.r.value_text || num(tw0.r.value, tw0.r.unit)), 'debates', 'value', tw0.i), el('span', 'l', tw0.r.metric)); c.append(b); }
      if (st0) { const s = el('div', 'twf-street'); s.append('Street · ' + st0.r.metric + ': ', mark(el('span', null, st0.r.value_text || num(st0.r.value, st0.r.unit)), 'debates', 'value', st0.i)); c.append(s); }
      const v = el('p', 'twf-view'); v.append(el('b', null, 'My view: '), el('span', placeholder(first.my_view) ? 'warn' : null, placeholder(first.my_view) ? 'to be written by Thomas' : first.my_view)); c.append(v);
      const det = el('details'); det.append(el('summary', null, 'All figures and what settles it'));
      const tb = el('table', 'tw-table'); tb.dataset.source = 'debates';
      const bd = el('tbody');
      rows.filter((x) => x.r.metric).forEach((x) => { const tr = el('tr'); tr.append(el('td', null, (x.r.side === 'street' ? 'Street · ' : 'Twin · ') + x.r.metric), mark(el('td', 'num', x.r.value_text || num(x.r.value, x.r.unit)), 'debates', 'value', x.i), el('td', 'tw-note', x.r.as_of ? x.r.source_label + ' · ' + x.r.as_of : x.r.source_label || '')); bd.append(tr); });
      tb.append(bd); det.append(tb);
      if (first.settles) { const s = el('p', 'tw-note'); s.append(el('b', null, 'What settles it: '), document.createTextNode(first.settles)); det.append(s); }
      c.append(det);
      if (first.tab) { const b = el('button', 'twf-link', 'Open ' + first.tab + ' →'); b.type = 'button'; b.addEventListener('click', () => window.twfOpen(first.tab)); c.append(b); }
      box.append(c);
    });
  }

  // ---------- Next print ----------
  function drawPrint() {
    const box = document.getElementById('ps-strips'); if (!box) return;
    const d = dash.data('printsetup');
    if (d.status === 'error') return tw.fail(box);
    if (!ok(d) || !d.data.length) return;
    const r0 = d.data[0];
    const qd = new Date(r0.quarter); document.getElementById('ps-title').textContent = (window.tw && tw.qlabel ? tw.qlabel(r0.quarter) : 'Q' + (Math.floor(qd.getUTCMonth() / 3) + 1) + ' ' + String(qd.getUTCFullYear()).slice(2)) + ' print setup';
    document.getElementById('ps-note').textContent = (r0.method || '') + ' Each row has its own scale.';
    const lg = document.getElementById('ps-legend'); lg.replaceChildren();
    [['band', C[0], 'Twin 80% range (rescaled)'], ['dot', 'var(--color-fg)', 'Twin median'], ['ring', 'var(--color-fg)', 'Frozen pre-print median'], ['bracket', 'var(--cds-chart-muted)', 'Guidance'], ['diamond', C[3], 'Street']].forEach(([k, c, n]) => { const s = el('span'); const w = el('i', 'tw-sw'); w.style.background = k === 'ring' || k === 'bracket' ? 'transparent' : c; w.style.borderColor = c; if (k === 'band') w.style.opacity = '.35'; if (k !== 'band' && k !== 'bracket') w.style.borderRadius = '50%'; s.append(w, n); lg.append(s); });
    box.replaceChildren();
    const t = tw.tip(box);
    d.data.forEach((r, i) => {
      const row = el('div', 'twf-strip'); row.dataset.key = r.metric;
      const lab = el('div'); lab.append(el('div', null, r.label)); if (r.note) lab.append(el('div', 'tw-note', r.note));
      const vals = [r.p10_scaled, r.p90_scaled, r.p50, r.frozen_p50, r.guide_lo, r.guide_hi, r.street].filter((v) => v != null && isFinite(v));
      const lo = Math.min(...vals), hi = Math.max(...vals), pad = (hi - lo) * 0.12 || Math.abs(hi) * 0.02 || 1;
      const sv = el('div'); const W = 400, H = 34;
      const x = d3.scaleLinear([lo - pad, hi + pad], [6, W - 6]);
      const svg = d3.select(sv).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('preserveAspectRatio', 'none');
      svg.append('rect').attr('x', x(r.p10_scaled)).attr('width', Math.max(2, x(r.p90_scaled) - x(r.p10_scaled))).attr('y', 9).attr('height', 12).attr('rx', 3).attr('fill', C[0]).attr('fill-opacity', 0.3);
      if (r.guide_lo != null && r.guide_hi != null) svg.append('path').attr('d', `M${x(r.guide_lo)},23V28H${x(r.guide_hi)}V23`).attr('fill', 'none').attr('stroke', 'var(--cds-chart-muted)').attr('stroke-width', 1.5).attr('vector-effect', 'non-scaling-stroke');
      if (r.frozen_p50 != null) svg.append('ellipse').attr('cx', x(r.frozen_p50)).attr('cy', 15).attr('rx', 5).attr('ry', 5).attr('fill', 'var(--color-panel)').attr('stroke', 'var(--color-fg)').attr('stroke-width', 1.5).attr('vector-effect', 'non-scaling-stroke');
      svg.append('ellipse').attr('cx', x(r.p50)).attr('cy', 15).attr('rx', 3.5).attr('ry', 3.5).attr('fill', 'var(--color-fg)');
      if (r.street != null) svg.append('path').attr('d', `M${x(r.street)},8l5,7l-5,7l-5,-7z`).attr('fill', C[3]);
      const m = el('div', 'm'); m.append(mark(el('div', null, num(r.p50, r.unit)), 'printsetup', 'p50', i));
      const rg = el('div', 'tw-note'); rg.append(mark(el('span', null, num(r.p10_scaled, r.unit)), 'printsetup', 'p10_scaled', i), ' – ', mark(el('span', null, num(r.p90_scaled, r.unit)), 'printsetup', 'p90_scaled', i)); m.append(rg);
      row.append(lab, sv, m);
      sv.addEventListener('mousemove', (ev) => {
        t.replaceChildren(el('div', 'k', r.label), el('div', null, 'Twin median: ' + num(r.p50, r.unit)), el('div', null, 'Twin 80% range: ' + num(r.p10_scaled, r.unit) + ' – ' + num(r.p90_scaled, r.unit)));
        if (r.frozen_p50 != null) t.append(el('div', null, 'Frozen pre-print: ' + num(r.frozen_p50, r.unit)));
        if (r.guide_lo != null) t.append(el('div', null, 'Guide: ' + num(r.guide_lo, r.unit) + ' – ' + num(r.guide_hi, r.unit)));
        if (r.street != null) t.append(el('div', null, 'Street: ' + num(r.street, r.unit)));
        const rc = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rc.left, ev.clientY - rc.top);
      });
      sv.addEventListener('mouseleave', () => { t.hidden = true; });
      box.append(row);
    });
  }
  function drawMiss() {
    const tb = document.querySelector('#ms-table tbody'); if (!tb) return;
    const d = dash.data('miss');
    if (d.status === 'error') return tw.fail(tb);
    if (!ok(d)) return;
    tb.replaceChildren();
    if (d.data.length && d.data[0].kind === 'line') { const n = document.querySelector('#ms-card .tw-note'); if (n) n.textContent = 'Each line as frozen before the print against what was reported (twin minus reported). These lines are not split through an identity.'; }
    if (!d.data.length) { const n = document.querySelector('#ms-card .tw-note'); if (n) n.textContent = 'No forecast was frozen before the last print for this twin, so there is nothing to score yet.'; }
    d.data.forEach((r, i) => {
      const tr = el('tr');
      tr.append(el('td', 'tw-note', r.identity), el('td', null, r.driver));
      tr.append(mark(el('td', 'num', num(r.frozen, r.value_unit)), 'miss', 'frozen', i), mark(el('td', 'num', num(r.actual, r.value_unit)), 'miss', 'actual', i));
      tr.append(mark(el('td', 'num', num(r.contribution, r.unit)), 'miss', 'contribution', i));
      tb.append(tr);
    });
  }

  nav(); shells();
  const PD = { box: 'pd-chart-tier', card: 'pd-card', ds: 'price28_dist', hd: 'price28', k: ['price_end27_p10', 'price_end27_p50', 'price_end27_p90'] };
  const PT = { box: 'ptor-chart', card: 'ptor-card', ds: 'price28_tornado' };
  const charts = () => { drawValueDist(); drawTornado(); drawValueDist(PD); drawTornado(PT); };
  const all = () => [arrange, drawStance, drawTiles, drawPriceTiles, drawStreet, charts, drawDebates, drawPrint, drawMiss].forEach((f) => { try { f(); } catch (e) { console.error('front tier: ' + f.name, e); } });
  dash.onData(all); window.addEventListener('tw-show', () => { try { charts(); } catch (e) { console.error('front tier', e); } });
})();
