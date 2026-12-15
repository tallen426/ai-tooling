/* Multiple tab, generic version (MP006, proposed; the META tab is MP005, approved 7 Dec 2026). Loads before front.js.
   Datasets (analysis/mp006/multiple_all.py): mm_meta, mm_attr, mm_series, mm_recent, mm_roll, mm_prints, mm_rates.
   Labels (multiple, earnings basis, top line, guide) come from mm_meta, so one file serves every twin. Every figure is marked
   to its dataset row. */
(() => {
  const C = dash.colors;
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const mark = (e, src, field, row) => { e.dataset.source = src; e.dataset.field = field; e.dataset.row = String(row); return e; };
  const ok = (d) => d && d.status === 'ok';
  const fin = (v) => v != null && isFinite(v);
  const pct = (v, d = 1) => (!fin(v) ? '—' : (v >= 0 ? '+' : '−') + Math.abs(100 * v).toFixed(d) + '%');
  const pp = (v, d = 1) => (!fin(v) ? '—' : (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(d) + 'pp');
  const x1 = (v) => (!fin(v) ? '—' : v.toFixed(1) + 'x');
  const usd = (v, d = 2) => (!fin(v) ? '—' : '$' + v.toFixed(d));
  const big = (v) => (!fin(v) ? '—' : '$' + (v / 1e9).toFixed(1) + 'bn');
  const dlab = (s) => d3.utcFormat('%-d %b %y')(new Date(s));
  const qlab = (s) => { const d = new Date(s + '-15'); return 'Q' + (Math.floor(d.getUTCMonth() / 3) + 1) + ' ' + String(d.getUTCFullYear()).slice(2); };
  const css = `
.twm-two { display: grid; gap: var(--cds-gap-md); grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr)); }
.twm-ctrl { display: flex; flex-wrap: wrap; gap: var(--cds-gap-sm); align-items: center; }
.twm-tbl td.num, .twm-tbl th.num { text-align: right; }
.twm-tbl td { white-space: nowrap; }
.twm-tbl .neg { color: var(--color-bad); }
.twm-tbl tr.hl td { font-weight: var(--cds-font-weight-medium); }
.twm-lead { margin: 0; font-size: var(--cds-font-size-body); max-width: 80ch; }
`;
  const stl = el('style'); stl.textContent = css; (document.querySelector('.tw') || document.body).prepend(stl);

  // ---------- tab button and section ----------
  const nav = document.querySelector('.tw-tabs');
  if (!nav || document.getElementById('tab-multiple')) return;
  const btn = el('button', 'tw-tab', 'Multiple'); btn.id = 'tab-multiple'; btn.type = 'button'; btn.setAttribute('role', 'tab'); btn.dataset.page = 'multiple'; btn.setAttribute('aria-selected', 'false');
  const after = document.getElementById('tab-debates'); if (after) after.after(btn); else nav.prepend(btn);
  const sec = el('section', 'tw-page'); sec.id = 'multiple'; sec.setAttribute('role', 'tabpanel'); sec.setAttribute('aria-labelledby', 'tab-multiple'); sec.hidden = true;
  const deb = document.getElementById('debates'); if (deb) deb.after(sec); else document.querySelector('.tw').append(sec);
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tw-tab').forEach((t) => t.setAttribute('aria-selected', String(t === btn)));
    document.querySelectorAll('.tw-page').forEach((p) => { p.hidden = p.id !== 'multiple'; });
    if (dash.setLink) dash.setLink('multiple'); window.twActive = 'multiple'; window.dispatchEvent(new Event('tw-show'));
  });
  window.addEventListener('tw-show', () => {
    btn.setAttribute('aria-selected', String(window.twActive === 'multiple'));
    const es = document.getElementById('twf-engine');
    if (es && window.twActive === 'multiple') { es.value = ''; es.classList.remove('is-on'); }
  });
  if (location.hash === '#multiple') setTimeout(() => btn.click(), 0);

  const card = (id, title) => { const c = el('div', 'tw-card'); c.id = id; const h = el('h2', null, title || ''); c.append(h); return c; };
  const banner = el('div', 'tw-banner'); banner.id = 'mm-banner';
  const lead = el('p', 'twm-lead'); lead.id = 'mm-lead';
  const cA = card('mm-attr-card', 'Where the return came from: earnings or the multiple');
  const ctlA = el('div', 'twm-ctrl'); const selA = el('select', 'tw-sel'); selA.id = 'mm-attr-view'; selA.setAttribute('aria-label', 'Windows');
  ctlA.append(selA); const noteA = el('p', 'tw-note'); noteA.id = 'mm-attr-note';
  const chA = el('div', 'tw-chart'); chA.id = 'mm-attr-chart'; chA.dataset.source = 'mm_attr';
  const lgA = el('div', 'tw-legend');
  const tbA = el('div', 'tw-table-box'); tbA.id = 'mm-attr-table'; tbA.dataset.source = 'mm_attr';
  cA.append(ctlA, noteA, chA, lgA, tbA);
  const cB = card('mm-pe-card', 'The multiple over time'); const noteB = el('p', 'tw-note'); noteB.id = 'mm-pe-note';
  const chB = el('div', 'tw-chart'); chB.id = 'mm-pe-chart'; chB.dataset.source = 'mm_series';
  const lgB = el('div', 'tw-legend'); lgB.id = 'mm-pe-legend';
  cB.append(noteB, chB, lgB);
  const two = el('div', 'twm-two');
  const cC = card('mm-recent-card', 'The last six months: Street estimates against the price');
  const noteC = el('p', 'tw-note'); noteC.id = 'mm-recent-note';
  const tbC = el('div', 'tw-table-box'); tbC.id = 'mm-recent-table'; tbC.dataset.source = 'mm_recent';
  cC.append(noteC, tbC);
  const cD = card('mm-roll-card', 'The calendar roll');
  const noteD = el('p', 'tw-note'); noteD.id = 'mm-roll-note';
  const chD = el('div', 'tw-chart'); chD.id = 'mm-roll-chart'; chD.dataset.source = 'mm_roll'; chD.style.minHeight = '220px';
  const tbD = el('div', 'tw-table-box'); tbD.id = 'mm-roll-table'; tbD.dataset.source = 'mm_roll';
  cD.append(noteD, chD, tbD);
  two.append(cC, cD);
  const cE = card('mm-prints-card', 'What re-rated the stock on its prints');
  const noteE = el('p', 'tw-note'); noteE.id = 'mm-prints-note';
  const twoE = el('div', 'twm-two');
  const bq = el('div'); const bqNote = el('p', 'tw-note'); bq.append(el('h3', null, 'By what was reported'), bqNote);
  const tbEq = el('div', 'tw-table-box'); tbEq.id = 'mm-q-table'; tbEq.dataset.source = 'mm_prints'; bq.append(tbEq);
  const bg = el('div'); const bgNote = el('p', 'tw-note'); bg.append(el('h3', null, 'By what was guided'), bgNote);
  const tbEg = el('div', 'tw-table-box'); tbEg.id = 'mm-g-table'; tbEg.dataset.source = 'mm_prints'; bg.append(tbEg);
  twoE.append(bq, bg);
  const hE = el('h3'); const chE = el('div', 'tw-chart'); chE.id = 'mm-prints-chart'; chE.dataset.source = 'mm_prints';
  const lgE = el('div', 'tw-legend'); lgE.id = 'mm-prints-legend';
  const fitE = el('div', 'tw-table-box'); fitE.id = 'mm-fit-table'; fitE.dataset.source = 'mm_prints';
  const detE = el('details'); detE.append(el('summary', 'tw-note', 'Every print, with the guide text'));
  const allE = el('div', 'tw-table-box'); allE.id = 'mm-print-rows'; allE.dataset.source = 'mm_prints'; detE.append(allE);
  cE.append(noteE, twoE, hE, chE, lgE, el('h3', null, 'One regression, inputs standardised'), fitE, detE);
  const cF = card('mm-rates-card', 'How the stock has traded against the 10-year yield');
  cF.append(el('p', 'tw-note', 'Weekly returns outside print weeks (mostly the multiple, since earnings barely move in a week) on the change in the 10-year Treasury yield. Percent per +10bp, by year; the sign has changed with the regime.'));
  const chF = el('div', 'tw-chart'); chF.id = 'mm-rates-chart'; chF.dataset.source = 'mm_rates'; chF.style.minHeight = '220px';
  const lgF = el('div', 'tw-legend'); lgF.id = 'mm-rates-legend';
  cF.append(chF, lgF);
  sec.append(banner, lead, cA, cB, two, cE, cF);

  // ---------- helpers ----------
  const on = () => window.twActive === 'multiple';
  const tip = (box) => tw.tip(box);
  const put = (box, t, ev) => { const r = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - r.left, ev.clientY - r.top); };
  const rowsOf = (id) => { const d = dash.data(id); return ok(d) ? d.data.map((r, i) => ({ ...r, _i: i })) : null; };
  const table = (heads, rows) => { const t = el('table', 'tw-table twm-tbl'); const h = el('thead'); const tr = el('tr'); heads.forEach(([x, c]) => tr.append(el('th', c || null, x))); h.append(tr); const b = el('tbody'); rows.forEach((r) => b.append(r)); t.append(h, b); return t; };
  const cls = (v) => 'num' + (v == null ? '' : v < 0 ? ' neg' : '');
  const legend = (box, items) => box.replaceChildren(...items.map(([c, n]) => { const s = el('span'); const w = el('i', 'tw-sw'); w.style.background = c; s.append(w, n); return s; }));
  const meta = () => { const m = rowsOf('mm_meta'); return m && m[0]; };
  const isEV = (M) => M && M.kind === 'ev';
  const money = (M, v) => (isEV(M) ? big(v) : usd(v));
  const empty = (box, text) => box.replaceChildren(el('p', 'tw-note', text));

  function drawHead() {
    const M = meta(); if (!M) return;
    const ev = isEV(M);
    banner.replaceChildren(el('b', null, 'Analysis layer (MP006, approved by Thomas 7 Dec 2026), outside the estimated graph. '),
      (ev
        ? 'The multiple is EV / (Adjusted EBITDA − SBC) on trailing reported quarters (the basis of the end-2027 price), with EV = price × diluted shares + debt − cash and investments. The price change splits into earnings per share, the multiple, and a small balance-sheet term (net cash per share). The Street lens is EV / next-twelve-months revenue, since the archived Street pages carry no EBITDA estimates. '
        : 'The multiple is P/E on after-tax operating EPS (operating income × (1 − the twin’s tax rate) / diluted shares; the basis of the end-2027 price). The Street lens is P/E on Street EPS as published, which can include items the operating basis leaves out. ')
      + 'Street estimates come from archived Yahoo Finance analysis pages (Wayback Machine snapshots, grade B). The tax rate, the forward blend, the cap on near-zero earnings and the print buckets are judgments; the design follows MP005 and was chosen after seeing the META history. Not investment advice.');
    cB.querySelector('h2').textContent = 'The ' + M.mult_name + ' over time';
    noteB.textContent = 'Weekly. Trailing ' + M.mult_name + ' uses the four reported quarters known at the time and steps on each release. Realised forward uses the next four quarters that were actually reported: perfect foresight, history only. Street ' + M.street_mult_name + ' is on next-twelve-months Street ' + M.est_name + ' at each archived snapshot. Multiples above ' + M.cap + 'x (near-zero earnings) are left out.';
    bqNote.textContent = (M.top_name[0].toUpperCase() + M.top_name.slice(1)) + ' growth accelerating or not (year on year) crossed with ' + M.margin_name + ' up or down (year on year).';
    bgNote.textContent = M.has_guides
      ? 'Next-quarter ' + M.top_name + ' guide growth (midpoint) above or below the growth just reported, crossed with the guided ' + M.prof_name + ' margin above or below the same quarter a year earlier. ' + M.guides
      : M.guides;
    hE.textContent = M.has_guides ? 'Day-one reaction against the ' + M.top_name + ' guide' : 'Day-one reaction against reported growth acceleration';
  }

  function drawLead() {
    const M = meta(); const a = rowsOf('mm_attr'), r = rowsOf('mm_roll'), rc = rowsOf('mm_recent'), p = rowsOf('mm_prints');
    if (!M || !a || !r || !rc || !p) return;
    const sh = a.find((x) => x.kind === 'share'), s = r.find((x) => x.kind === 'sum'), rg = rc.find((x) => x.kind === 'range'), last = r.filter((x) => x.kind === 'path').pop();
    const fit = p.find((x) => x.kind === 'fit');
    const parts = [];
    if (sh) parts.push('Across ', mark(el('span', null, String(sh.n)), 'mm_attr', 'n', sh._i), ' print-to-print windows since ', mark(el('span', null, dlab(M.attr_start)), 'mm_meta', 'attr_start', 0), ', ',
      mark(el('b', null, Math.round(100 * sh.value) + '%'), 'mm_attr', 'value', sh._i), ' of the stock’s absolute moves came from the multiple (' + M.mult_name + '). ');
    if (rg) parts.push('Over the last six months the Street ' + M.street_mult_name + ' has run from ', mark(el('span', null, x1(rg.lo)), 'mm_recent', 'lo', rg._i), ' to ', mark(el('span', null, x1(rg.hi)), 'mm_recent', 'hi', rg._i), '. ');
    if (s && last) parts.push('Holding today’s ', mark(el('span', null, x1(s.ntm_multiple)), 'mm_roll', 'ntm_multiple', s._i), ' forward multiple, the calendar alone takes the price to ',
      mark(el('span', null, usd(last.price_at_constant_multiple, 0)), 'mm_roll', 'price_at_constant_multiple', last._i), ' by the end of 2027 (', mark(el('span', null, pct(last.drift_vs_today)), 'mm_roll', 'drift_vs_today', last._i), '). ');
    if (fit) parts.push('On prints, ' + (M.has_guides ? 'reported quality and what was guided together explain ' : 'reported quality explains '), mark(el('span', null, Math.round(100 * fit.r2) + '%'), 'mm_prints', 'r2', fit._i),
      ' of the day-one variance' + (M.has_guides ? ' (reported quality alone: ' : '.'), ...(M.has_guides ? [mark(el('span', null, Math.round(100 * fit.r2_reported_quality_only) + '%'), 'mm_prints', 'r2_reported_quality_only', fit._i), ').'] : []));
    if (!parts.length) parts.push('Too little history on this basis for a summary.');
    lead.replaceChildren(...parts);
  }

  function attrViews(a, M) {
    const v = [['year', 'Calendar years (trailing ' + M.earn_name + ')'], ['print', 'Print to print (trailing)'], ['fwd', 'Calendar years (realised forward, hindsight)'], ['street', 'Calendar years (Street ' + M.street_mult_name + ')']];
    return v.filter(([k]) => a.some((r) => r.kind === k));
  }

  function drawAttr() {
    const M = meta(); const a = rowsOf('mm_attr'); if (!a || !M) { const d = dash.data('mm_attr'); if (d && d.status === 'error') tw.fail(chA); return; }
    const views = attrViews(a, M);
    if (!views.length) { empty(chA, 'No window has positive trailing earnings under the cap on this basis yet.'); tbA.replaceChildren(); return; }
    if (selA.options.length !== views.length) { const cur = selA.value; selA.replaceChildren(...views.map(([v, t]) => new Option(t, v))); if (views.some(([v]) => v === cur)) selA.value = cur; }
    const view = selA.value, fwd = view === 'fwd', str = view === 'street', ev = isEV(M) && !str;
    const rows = a.filter((r) => r.kind === view);
    const kE = str ? 'st_est_ret' : fwd ? 'fwd_eps_ret' : 'eps_ret', kM = str ? 'st_multiple_ret' : fwd ? 'fwd_multiple_ret' : 'multiple_ret';
    const m0 = str ? 'spe0' : fwd ? 'fpe0' : 'pe0', m1 = str ? 'spe1' : fwd ? 'fpe1' : 'pe1';
    const eName = str ? 'Street NTM ' + M.est_name + (isEV(M) ? ' (and net cash)' : '') : (fwd ? 'Realised forward ' : 'Trailing ') + M.earn_name;
    const mName = str ? 'Street ' + M.street_mult_name : M.mult_name;
    noteA.textContent = (str
      ? 'Each year from the last archived Street snapshot of the year before to the last of this one (dates in the table): the price change split into the change in next-twelve-months Street ' + M.est_name + ' and the change in the ' + M.street_mult_name + ' on it. Point in time: what the Street expected then.'
      : fwd
        ? 'Each year’s price change split into the change in realised forward earnings and the multiple on them. Perfect foresight: what multiple the price paid for the earnings that did arrive. Ends at the last date with four reported quarters ahead.'
        : 'Log split of each window’s price change into ' + eName + ' and the ' + mName + (ev ? ', plus net cash per share (the remainder)' : '') + '; the bars add to the price change (the tick). ' + (view === 'print' ? 'Each window runs from the close before one print’s reaction to the close before the next.' : 'Windows start ' + dlab(M.attr_start) + ', the first date from which trailing earnings stay positive with the multiple under ' + M.cap + 'x.'));
    legend(lgA, [[C[0], str ? 'Street estimate' : 'Earnings'], [C[1], 'Multiple'], ...(ev ? [[C[2], 'Net cash per share']] : []), ['var(--color-fg)', 'Price (tick)']]);
    if (on()) {
      chA.replaceChildren();
      const lab = (r) => (view === 'print' ? r.window.replace('Print ', '').replace(' to latest', ' →') : r.window);
      const W = Math.max(300, chA.clientWidth), RH = view === 'print' ? 20 : 30, H = rows.length * RH + 28, lw = view === 'print' ? 92 : 120;
      const L = (v) => Math.log(1 + (v || 0));
      const vals = rows.flatMap((r) => { const e = L(r[kE]), m = L(r[kM]), o = ev ? L(r.other_ret) : 0; return [0, e, e + m, e + m + o, L(r.price_ret)]; });
      const x = d3.scaleLinear(d3.extent(vals), [lw + 6, W - 48]).nice();
      const svg = d3.select(chA).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
      svg.append('g').selectAll('line').data(x.ticks(6)).join('line').attr('x1', x).attr('x2', x).attr('y1', 14).attr('y2', H - 4).attr('stroke', (v) => (v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
      svg.append('g').selectAll('text').data(x.ticks(6)).join('text').attr('x', x).attr('y', 10).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => d3.format('+.0%')(Math.expm1(v)));
      const t = tip(chA);
      rows.forEach((r, i) => {
        const y = 18 + i * RH, e = L(r[kE]), m = L(r[kM]), o = ev ? L(r.other_ret) : 0, h = RH - 8;
        const g = svg.append('g');
        g.append('text').attr('x', lw).attr('y', y + h / 2).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', view === 'print' ? 10.5 : 12).attr('fill', 'var(--color-fg)').text(lab(r));
        g.append('rect').attr('x', x(Math.min(0, e))).attr('width', Math.abs(x(e) - x(0))).attr('y', y).attr('height', h).attr('rx', 2).attr('fill', C[0]).attr('fill-opacity', 0.85);
        g.append('rect').attr('x', x(Math.min(e, e + m))).attr('width', Math.abs(x(e + m) - x(e))).attr('y', y + 2).attr('height', h - 4).attr('rx', 2).attr('fill', C[1]).attr('fill-opacity', 0.85);
        if (ev) g.append('rect').attr('x', x(Math.min(e + m, e + m + o))).attr('width', Math.abs(x(e + m + o) - x(e + m))).attr('y', y + 4).attr('height', h - 8).attr('rx', 1).attr('fill', C[2]).attr('fill-opacity', 0.9);
        g.append('line').attr('x1', x(L(r.price_ret))).attr('x2', x(L(r.price_ret))).attr('y1', y - 2).attr('y2', y + h + 2).attr('stroke', 'var(--color-fg)').attr('stroke-width', 2.5);
        g.append('rect').attr('x', 0).attr('width', W).attr('y', y - 2).attr('height', RH).attr('fill', 'transparent')
          .on('mousemove', (evn) => { t.replaceChildren(el('div', 'k', r.window + ' · ' + r.from + ' to ' + r.to), el('div', null, 'Price ' + pct(r.price_ret)), el('div', null, eName + ' ' + pct(r[kE])), el('div', null, mName + ' ' + pct(r[kM]) + ' (' + x1(r[m0]) + ' → ' + x1(r[m1]) + ')'), ...(ev ? [el('div', null, 'Net cash per share ' + pct(r.other_ret))] : [])); put(chA, t, evn); })
          .on('mouseleave', () => { t.hidden = true; });
      });
    }
    const trs = rows.map((r) => {
      const tr = el('tr'); tr.append(el('td', null, r.window), el('td', 'tw-note', r.from + ' → ' + r.to));
      tr.append(mark(el('td', cls(r.price_ret), pct(r.price_ret)), 'mm_attr', 'price_ret', r._i), mark(el('td', cls(r[kE]), pct(r[kE])), 'mm_attr', kE, r._i), mark(el('td', cls(r[kM]), pct(r[kM])), 'mm_attr', kM, r._i));
      if (ev) tr.append(mark(el('td', cls(r.other_ret), pct(r.other_ret)), 'mm_attr', 'other_ret', r._i));
      tr.append(mark(el('td', 'num', x1(r[m0])), 'mm_attr', m0, r._i), mark(el('td', 'num', x1(r[m1])), 'mm_attr', m1, r._i));
      return tr;
    });
    tbA.replaceChildren(table([['Window'], ['Dates'], ['Price', 'num'], [str ? 'Street est.' : 'Earnings', 'num'], ['Multiple', 'num'], ...(ev ? [['Net cash', 'num']] : []), ['Start', 'num'], ['End', 'num']], trs));
  }

  function drawPE() {
    const M = meta(); const s = rowsOf('mm_series');
    if (!s || !M) { const d = dash.data('mm_series'); if (d && d.status === 'error') tw.fail(chB); return; }
    if (!on()) return;
    const pts = s.map((r) => ({ ...r, d: new Date(r.week) })).filter((r) => r.mult_ttm != null || r.mult_fwd != null || r.mult_street != null);
    if (!pts.length) { empty(chB, 'No week has a positive multiple under the cap on this basis.'); return; }
    chB.replaceChildren();
    const W = Math.max(300, chB.clientWidth), H = 300, mL = 40, mB = 24;
    const ev = isEV(M), mR = ev ? 40 : 12;
    const ys = pts.flatMap((r) => (ev ? [r.mult_ttm, r.mult_fwd] : [r.mult_ttm, r.mult_fwd, r.mult_street])).filter((v) => v != null);
    const x = d3.scaleUtc(d3.extent(pts, (r) => r.d), [mL, W - mR]), y = d3.scaleLinear([0, (d3.max(ys) || 1) * 1.05], [H - mB, 10]).nice(5);
    const ss = pts.map((r) => r.mult_street).filter((v) => v != null);
    const y2 = ev && ss.length ? d3.scaleLinear([0, d3.max(ss) * 1.1], [H - mB, 10]).nice(5) : y;
    const svg = d3.select(chB).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - mR).attr('y1', y).attr('y2', y).attr('stroke', 'var(--cds-chart-grid)');
    svg.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => v + 'x');
    if (y2 !== y) svg.append('g').selectAll('text').data(y2.ticks(5)).join('text').attr('x', W - mR + 6).attr('y', y2).attr('dy', '0.32em').attr('font-size', 11).attr('fill', C[3]).text((v) => v + 'x');
    svg.append('g').selectAll('text').data(x.ticks(Math.max(2, Math.floor(W / 110)))).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((d) => d3.utcFormat('%Y')(d));
    const line = (k) => d3.line().defined((r) => r[k] != null).x((r) => x(r.d)).y((r) => y(r[k]));
    svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', C[0]).attr('stroke-width', 2).attr('d', line('mult_ttm'));
    svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', C[1]).attr('stroke-width', 2).attr('stroke-dasharray', '5 3').attr('d', line('mult_fwd'));
    const sp = pts.filter((r) => r.mult_street != null);
    svg.append('g').selectAll('path').data(sp).join('path').attr('transform', (r) => `translate(${x(r.d)},${y2(r.mult_street)})`).attr('d', d3.symbol(d3.symbolDiamond, 40)()).attr('fill', C[3]);
    legend(lgB, [[C[0], 'Trailing ' + M.mult_name], [C[1], 'Realised forward (hindsight)'], ...(sp.length ? [[C[3], 'Street ' + M.street_mult_name + ' (NTM' + (ev ? ', right axis' : '') + ')']] : [])]);
    const t = tip(chB); const hov = svg.append('line').attr('y1', 10).attr('y2', H - mB).attr('stroke', 'var(--cds-chart-axis)').attr('opacity', 0);
    svg.append('rect').attr('x', mL).attr('y', 0).attr('width', W - mL).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const [mx] = d3.pointer(ev); const r = pts[d3.bisectCenter(pts.map((p) => +p.d), +x.invert(mx))];
        hov.attr('x1', x(r.d)).attr('x2', x(r.d)).attr('opacity', 1);
        t.replaceChildren(el('div', 'k', 'Week of ' + dlab(r.week)), el('div', null, 'Price ' + usd(r.PX)), el('div', null, 'Trailing ' + M.mult_name + ' ' + x1(r.mult_ttm) + ' on ' + usd(r.e_ttm) + ' ' + M.earn_name), el('div', null, 'Realised forward ' + x1(r.mult_fwd)));
        if (r.mult_street != null) t.append(el('div', null, 'Street ' + M.street_mult_name + ' ' + x1(r.mult_street)));
        t.append(el('div', null, '10-year yield ' + (r.TNX == null ? '—' : r.TNX.toFixed(2) + '%')));
        put(chB, t, ev);
      })
      .on('mouseleave', () => { t.hidden = true; hov.attr('opacity', 0); });
  }

  function drawRecent() {
    const M = meta(); const rc = rowsOf('mm_recent'); if (!rc || !M) return;
    const legs = rc.filter((r) => r.kind === 'leg'), sp = rc.find((r) => r.kind === 'split'), snaps = rc.filter((r) => r.kind === 'snap');
    if (!snaps.length) { noteC.textContent = 'No archived Street snapshot in the last six months for this ticker.'; tbC.replaceChildren(); return; }
    const nm = M.est_name === 'EPS' ? 'EPS' : 'revenue';
    noteC.replaceChildren('Each leg splits the price change into the change in next-twelve-months Street ' + nm + (isEV(M) ? ' (with net cash)' : '') + ' and the change in the ' + M.street_mult_name + ' on it, between archived snapshots. ',
      ...(sp ? ['End to end (', dlab(sp.from), ' to ', dlab(sp.to), ') the price moved ', mark(el('span', null, pct(sp.price_ret)), 'mm_recent', 'price_ret', sp._i), ', Street estimates ', mark(el('span', null, pct(sp.est_ret)), 'mm_recent', 'est_ret', sp._i), ' and the multiple ', mark(el('span', null, pct(sp.multiple_ret)), 'mm_recent', 'multiple_ret', sp._i), '. '] : []),
      'Legs under about 2% are within vendor noise; the last row is the latest close against the latest snapshot.');
    const trs = legs.map((r) => {
      const tr = el('tr'); const s1 = snaps.find((q) => q.date === r.to);
      tr.append(el('td', null, dlab(r.from) + ' → ' + dlab(r.to)), mark(el('td', cls(r.price_ret), pct(r.price_ret)), 'mm_recent', 'price_ret', r._i), mark(el('td', cls(r.est_ret), pct(r.est_ret)), 'mm_recent', 'est_ret', r._i), mark(el('td', cls(r.multiple_ret), pct(r.multiple_ret)), 'mm_recent', 'multiple_ret', r._i));
      const m = el('td', 'num'); if (s1) mark(m, 'mm_recent', 'mult', s1._i); m.textContent = s1 ? x1(s1.mult) : '—'; tr.append(m);
      return tr;
    });
    tbC.replaceChildren(table([['Leg'], ['Price', 'num'], ['Street ' + nm, 'num'], ['Multiple', 'num'], [M.street_mult_name + ' at end', 'num']], trs));
  }

  function drawRoll() {
    const M = meta(); const r = rowsOf('mm_roll'); if (!r || !M) return;
    const s = r.find((x) => x.kind === 'sum'), path = r.filter((x) => x.kind === 'path');
    if (!s || !path.length) { noteD.textContent = 'Needs a current Street snapshot with two fiscal years; none on file for this ticker.'; chD.replaceChildren(); tbD.replaceChildren(); return; }
    const lab = path.find((x) => x.date.endsWith('09-08')), last = path[path.length - 1];
    const f = (v) => money(M, v); const fy = (k) => 'FY' + String(s.fy1 + k).slice(2);
    noteD.replaceChildren('Hold today’s Street ' + M.est_name + ' (' + fy(0) + ' ', mark(el('span', null, f(s.v1)), 'mm_roll', 'v1', s._i), ', ' + fy(1) + ' ', mark(el('span', null, f(s.v2)), 'mm_roll', 'v2', s._i),
      ', ' + fy(2) + ' ', mark(el('span', null, f(s.v3)), 'mm_roll', 'v3', s._i), ', ' + fy(1) + ' grown ', mark(el('span', null, pct(s.g3)), 'mm_roll', 'g3', s._i), '; ' + (M.notes || '').replace(/^FY3 for the roll: /, '').replace(/\.$/, '') + ') and today’s ',
      mark(el('span', null, x1(s.ntm_multiple)), 'mm_roll', 'ntm_multiple', s._i), ' ' + M.street_mult_name + ' on the next twelve months, and let only the calendar move. ',
      ...(lab ? ['Back from Labor Day the price at the same multiple is ', mark(el('span', null, usd(lab.price_at_constant_multiple, 0)), 'mm_roll', 'price_at_constant_multiple', lab._i), '; '] : []),
      'at the end of 2027, ', mark(el('span', null, usd(last.price_at_constant_multiple, 0)), 'mm_roll', 'price_at_constant_multiple', last._i), '. The blend weights each fiscal year by the share of its days ahead (fiscal years end in month ' + M.fye_month + '; a judgment).' + (M.street_note ? ' ' + M.street_note : ''));
    if (on()) {
      chD.replaceChildren();
      const pts = path.map((p) => ({ ...p, d: new Date(p.date) }));
      const W = Math.max(280, chD.clientWidth), H = 220, mL = 48, mB = 24;
      const ext = d3.extent(pts.map((p) => p.price_at_constant_multiple).concat([s.price]));
      const x = d3.scaleUtc(d3.extent(pts, (p) => p.d), [mL, W - 14]), y = d3.scaleLinear([ext[0] * 0.97, ext[1] * 1.02], [H - mB, 10]).nice(4);
      const svg = d3.select(chD).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
      svg.append('g').selectAll('line').data(y.ticks(4)).join('line').attr('x1', mL).attr('x2', W - 14).attr('y1', y).attr('y2', y).attr('stroke', 'var(--cds-chart-grid)');
      svg.append('g').selectAll('text').data(y.ticks(4)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => '$' + v);
      svg.append('g').selectAll('text').data(x.ticks(Math.max(2, Math.floor(W / 90)))).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((d) => d3.utcFormat('%b %y')(d));
      svg.append('line').attr('x1', mL).attr('x2', W - 14).attr('y1', y(s.price)).attr('y2', y(s.price)).attr('stroke', 'var(--color-fg-muted)').attr('stroke-dasharray', '4 3');
      svg.append('text').attr('x', W - 16).attr('y', y(s.price) + 14).attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text('price today ' + usd(s.price));
      svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', C[0]).attr('stroke-width', 2.2).attr('d', d3.line().x((p) => x(p.d)).y((p) => y(p.price_at_constant_multiple)));
      if (lab) { svg.append('line').attr('x1', x(new Date(lab.date))).attr('x2', x(new Date(lab.date))).attr('y1', 10).attr('y2', H - mB).attr('stroke', 'var(--cds-chart-axis)').attr('stroke-dasharray', '2 3'); svg.append('text').attr('x', x(new Date(lab.date)) - 4).attr('y', 20).attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text('Labor Day'); }
      const t = tip(chD);
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (p) => x(p.d)).attr('cy', (p) => y(p.price_at_constant_multiple)).attr('r', 3).attr('fill', C[0])
        .on('mousemove', (ev, p) => { t.replaceChildren(el('div', 'k', dlab(p.date)), el('div', null, 'NTM Street ' + M.est_name + ' ' + f(p.ntm)), el('div', null, 'Price at ' + x1(s.ntm_multiple) + ': ' + usd(p.price_at_constant_multiple, 0) + ' (' + pct(p.drift_vs_today) + ')')); put(chD, t, ev); })
        .on('mouseleave', () => { t.hidden = true; });
    }
    const keep = path.filter((p) => /-(01-01|04-01|07-01|09-08|10-01|12-31)$/.test(p.date) || p === path[0]);
    tbD.replaceChildren(table([['Date'], ['NTM ' + M.est_name, 'num'], ['Price at today’s multiple', 'num'], ['vs today', 'num']], keep.map((p) => {
      const tr = el('tr', p === lab ? 'hl' : null); tr.append(el('td', null, dlab(p.date)), mark(el('td', 'num', f(p.ntm)), 'mm_roll', 'ntm', p._i), mark(el('td', 'num', usd(p.price_at_constant_multiple, 0)), 'mm_roll', 'price_at_constant_multiple', p._i), mark(el('td', cls(p.drift_vs_today), pct(p.drift_vs_today)), 'mm_roll', 'drift_vs_today', p._i)); return tr;
    })));
  }

  function drawPrints() {
    const M = meta(); const p = rowsOf('mm_prints'); if (!p || !M) { const d = dash.data('mm_prints'); if (d && d.status === 'error') tw.fail(chE); return; }
    const prints = p.filter((r) => r.kind === 'print'), gb = p.filter((r) => r.kind === 'guide_bucket'), qb = p.filter((r) => r.kind === 'quality_bucket'), fit = p.filter((r) => r.kind === 'fit');
    const top = M.top_name[0].toUpperCase() + M.top_name.slice(1);
    const FEAT = { top_accel_pp: top + ' growth acceleration (reported)', margin_yoy_pp: M.margin_name[0].toUpperCase() + M.margin_name.slice(1) + ' change (reported)', guide_top_vs_growth_pp: top + ' guide vs growth just reported', guide_margin_vs_ly_pp: 'Guided ' + M.prof_name + ' margin vs a year earlier' };
    if (!prints.length) { noteE.textContent = 'Not enough trading history before the first print for a beta-adjusted reaction (250 sessions are needed).'; [tbEq, tbEg, fitE, allE, chE].forEach((b) => b.replaceChildren()); return; }
    const f0 = fit[0];
    noteE.replaceChildren(mark(el('span', null, String(prints.length)), 'mm_meta', 'first_print', 0), ' releases, ' + qlab(prints[0].q) + ' to ' + qlab(prints[prints.length - 1].q) + '. Reaction is the stock’s move net of the Nasdaq-100 times its beta (250 sessions before), on the session after the release and over 20 sessions. ',
      ...(f0 ? ['Reported quality alone explains ', mark(el('span', null, f0.r2_reported_quality_only.toFixed(2)), 'mm_prints', 'r2_reported_quality_only', f0._i), ' of the day-one variance (R²)', ...(M.has_guides ? ['; with what was guided, ', mark(el('span', null, f0.r2.toFixed(2)), 'mm_prints', 'r2', f0._i)] : []), '. '] : []),
      'Small sample: read directions, not decimals.');
    const btab = (rows) => (rows.length ? table([['Bucket'], ['Prints', 'num'], ['Day 1', 'num'], ['20 days', 'num'], ['Up on day 1', 'num']], rows.map((r) => {
      const tr = el('tr'); tr.append(el('td', null, r.label), mark(el('td', 'num', String(r.n)), 'mm_prints', 'n', r._i), mark(el('td', cls(r.ar_1d_mean), pct(r.ar_1d_mean)), 'mm_prints', 'ar_1d_mean', r._i), mark(el('td', cls(r.ar_20d_mean), pct(r.ar_20d_mean)), 'mm_prints', 'ar_20d_mean', r._i), mark(el('td', 'num', Math.round(100 * r.hit_1d) + '%'), 'mm_prints', 'hit_1d', r._i)); return tr;
    })) : el('p', 'tw-note', 'No guided prints with both inputs.'));
    tbEq.replaceChildren(btab(qb)); tbEg.replaceChildren(btab(gb));
    fitE.replaceChildren(fit.length ? table([['Input'], ['Day-1 move per 1 sd', 'num'], ['Correlation', 'num']], fit.map((r) => {
      const tr = el('tr'); tr.append(el('td', null, FEAT[r.feature] || r.feature), mark(el('td', cls(r.coef), pct(r.coef)), 'mm_prints', 'coef', r._i), mark(el('td', cls(r.corr), (r.corr >= 0 ? '+' : '−') + Math.abs(r.corr).toFixed(2)), 'mm_prints', 'corr', r._i)); return tr;
    })) : el('p', 'tw-note', 'Fewer than eight prints with every input: no regression.'));
    if (on()) {
      chE.replaceChildren();
      const xk = M.has_guides && prints.some((r) => r.guide_top_vs_growth_pp != null) ? 'guide_top_vs_growth_pp' : 'top_accel_pp';
      const ck = xk === 'guide_top_vs_growth_pp' ? 'guide_margin_vs_ly_pp' : 'margin_yoy_pp';
      const pts = prints.filter((r) => r[xk] != null);
      const W = Math.max(280, chE.clientWidth), H = 280, mL = 44, mB = 30;
      const x = d3.scaleLinear(d3.extent(pts.map((r) => r[xk]).concat([0])), [mL + 8, W - 14]).nice(), y = d3.scaleLinear(d3.extent(pts.map((r) => r.ar_1d).concat([0])), [H - mB, 12]).nice();
      const svg = d3.select(chE).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
      svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 14).attr('y1', y).attr('y2', y).attr('stroke', (v) => (v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
      svg.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => d3.format('+.0%')(v));
      svg.append('g').selectAll('text').data(x.ticks(6)).join('text').attr('x', x).attr('y', H - 14).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => (v > 0 ? '+' : '') + v + 'pp');
      svg.append('text').attr('x', W - 14).attr('y', H - 1).attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text(xk === 'guide_top_vs_growth_pp' ? 'next-quarter ' + M.top_name + ' guide growth minus growth just reported' : M.top_name + ' growth acceleration, pp');
      svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 12).attr('y2', H - mB).attr('stroke', 'var(--cds-chart-axis)').attr('stroke-dasharray', '3 3');
      const t = tip(chE);
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (r) => x(r[xk])).attr('cy', (r) => y(r.ar_1d)).attr('r', 6)
        .attr('fill', (r) => (r[ck] == null ? 'var(--cds-chart-muted)' : r[ck] > 0 ? C[1] : C[0])).attr('fill-opacity', 0.85).attr('stroke', 'var(--color-panel)')
        .on('mousemove', (ev, r) => { t.replaceChildren(el('div', 'k', qlab(r.q) + ' · released ' + r.release), el('div', null, 'Day 1 ' + pct(r.ar_1d) + ' · 20 days ' + pct(r.ar_20d)), el('div', null, 'Reported: ' + M.top_name + ' growth ' + pct(r.top_yoy) + ', accel ' + pp(r.top_accel_pp) + ', ' + M.margin_name + ' ' + pp(r.margin_yoy_pp)), ...(r.guide_top_vs_growth_pp != null ? [el('div', null, 'Guide vs growth ' + pp(r.guide_top_vs_growth_pp) + (r.guide_margin_vs_ly_pp != null ? ' · guided margin ' + pp(r.guide_margin_vs_ly_pp) : ''))] : [])); put(chE, t, ev); })
        .on('mouseleave', () => { t.hidden = true; });
      legend(lgE, ck === 'guide_margin_vs_ly_pp' ? [[C[0], 'Guided ' + M.prof_name + ' margin below a year earlier'], [C[1], 'Above'], ['var(--cds-chart-muted)', 'No profit guide']] : [[C[0], M.margin_name + ' down'], [C[1], M.margin_name + ' up']]);
    }
    allE.replaceChildren(table([['Quarter'], ['Released'], ['Day 1', 'num'], ['20 days', 'num'], ['Growth', 'num'], ['Accel', 'num'], ['Margin yoy', 'num'], ...(M.has_guides ? [['Guide vs growth', 'num'], ['Guided margin vs LY', 'num'], ['Guide text']] : [['Release']])], prints.slice().reverse().map((r) => {
      const tr = el('tr'); tr.append(el('td', null, qlab(r.q)), el('td', null, r.release), mark(el('td', cls(r.ar_1d), pct(r.ar_1d)), 'mm_prints', 'ar_1d', r._i), mark(el('td', cls(r.ar_20d), pct(r.ar_20d)), 'mm_prints', 'ar_20d', r._i),
        mark(el('td', 'num', pct(r.top_yoy)), 'mm_prints', 'top_yoy', r._i), mark(el('td', cls(r.top_accel_pp), pp(r.top_accel_pp)), 'mm_prints', 'top_accel_pp', r._i), mark(el('td', cls(r.margin_yoy_pp), pp(r.margin_yoy_pp)), 'mm_prints', 'margin_yoy_pp', r._i));
      if (M.has_guides) tr.append(mark(el('td', cls(r.guide_top_vs_growth_pp), pp(r.guide_top_vs_growth_pp)), 'mm_prints', 'guide_top_vs_growth_pp', r._i), mark(el('td', cls(r.guide_margin_vs_ly_pp), pp(r.guide_margin_vs_ly_pp)), 'mm_prints', 'guide_margin_vs_ly_pp', r._i));
      const nt = el('td', 'tw-note'); nt.style.whiteSpace = 'normal'; nt.style.minWidth = M.has_guides ? '18rem' : '4rem'; const u = tw.safeUrl(r.source);
      if (M.has_guides) nt.append((r.guide_text || '') + ' ');
      if (u) { const a = el('a', 'tw-link', 'filing'); a.href = u; a.target = '_blank'; a.rel = 'noopener noreferrer'; nt.append(a); }
      tr.append(nt); return tr;
    })));
  }

  function drawRates() {
    const M = meta(); const r = rowsOf('mm_rates'); if (!r || !M || !on()) return;
    const rows = r.filter((x) => x.period !== 'all');
    chF.replaceChildren();
    const W = Math.max(280, chF.clientWidth), H = 220, mL = 44, mB = 24;
    const x0 = d3.scaleBand(rows.map((x) => x.period), [mL, W - 10]).padding(0.25), xb = d3.scaleBand(['px', 'qqq'], [0, x0.bandwidth()]).padding(0.1);
    const v = rows.flatMap((x) => [x.px_pct_per_10bp, x.qqq_pct_per_10bp, 0]);
    const y = d3.scaleLinear(d3.extent(v), [H - mB, 10]).nice(4);
    const svg = d3.select(chF).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    svg.append('g').selectAll('line').data(y.ticks(4)).join('line').attr('x1', mL).attr('x2', W - 10).attr('y1', y).attr('y2', y).attr('stroke', (q) => (q === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
    svg.append('g').selectAll('text').data(y.ticks(4)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((q) => (q > 0 ? '+' : '') + q + '%');
    svg.append('g').selectAll('text').data(rows).join('text').attr('x', (x) => x0(x.period) + x0.bandwidth() / 2).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((x) => x.period);
    const t = tip(chF);
    [['px', 'px_pct_per_10bp', C[0]], ['qqq', 'qqq_pct_per_10bp', 'var(--cds-chart-muted)']].forEach(([k, f, c]) => svg.append('g').selectAll('rect').data(rows).join('rect')
      .attr('x', (x) => x0(x.period) + xb(k)).attr('width', xb.bandwidth()).attr('y', (x) => Math.min(y(0), y(x[f]))).attr('height', (x) => Math.abs(y(x[f]) - y(0))).attr('rx', 2).attr('fill', c)
      .on('mousemove', (ev, x) => { t.replaceChildren(el('div', 'k', x.period + ' · ' + x.n_weeks + ' weeks'), el('div', null, M.entity + ' ' + (x.px_pct_per_10bp >= 0 ? '+' : '') + x.px_pct_per_10bp.toFixed(2) + '% per +10bp (corr ' + x.corr.toFixed(2) + ')'), el('div', null, 'Nasdaq-100 ' + (x.qqq_pct_per_10bp >= 0 ? '+' : '') + x.qqq_pct_per_10bp.toFixed(2) + '%')); put(chF, t, ev); })
      .on('mouseleave', () => { t.hidden = true; }));
    const all = r.find((x) => x.period === 'all');
    legend(lgF, [[C[0], M.entity], ['var(--cds-chart-muted)', 'Nasdaq-100 (QQQ)']]);
    if (all) lgF.append(el('span', null, 'Whole sample: '), mark(el('span', null, (all.px_pct_per_10bp >= 0 ? '+' : '') + all.px_pct_per_10bp.toFixed(2) + '%'), 'mm_rates', 'px_pct_per_10bp', all._i));
  }

  selA.addEventListener('change', () => { try { drawAttr(); } catch (e) { console.error('multiple tab', e); } });
  const all = () => [drawHead, drawLead, drawAttr, drawPE, drawRecent, drawRoll, drawPrints, drawRates].forEach((f) => { try { f(); } catch (e) { console.error('multiple tab: ' + f.name, e); } });
  dash.onData(all); window.addEventListener('tw-show', () => { if (on()) all(); });
})();
