/* Multiple tab (MP005, approved by Thomas 2026-12-07). Loads before front.js so the tab joins the primary views.
   Datasets (analysis/multiple_module.py --dash): mm_attr, mm_series, mm_recent, mm_roll, mm_prints, mm_rates.
   Splits the stock's return into earnings and multiple, shows the multiple's path and the Street snapshots, the calendar roll
   of the forward multiple, what re-rated the stock on its prints (reported quality and what was guided), and the rates regime.
   Builds its own button and section; every figure is marked to its dataset row. */
(() => {
  const C = dash.colors;
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const mark = (e, src, field, row) => { e.dataset.source = src; e.dataset.field = field; e.dataset.row = String(row); return e; };
  const ok = (d) => d && d.status === 'ok';
  const pct = (v, d = 1) => (v == null || !isFinite(v) ? '—' : (v >= 0 ? '+' : '−') + Math.abs(100 * v).toFixed(d) + '%');
  const pp = (v, d = 1) => (v == null || !isFinite(v) ? '—' : (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(d) + 'pp');
  const x1 = (v) => (v == null || !isFinite(v) ? '—' : v.toFixed(1) + 'x');
  const usd = (v, d = 2) => (v == null || !isFinite(v) ? '—' : '$' + v.toFixed(d));
  const dlab = (s) => d3.utcFormat('%-d %b %y')(new Date(s));
  const css = `
.twm-two { display: grid; gap: var(--cds-gap-md); grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr)); }
.twm-ctrl { display: flex; flex-wrap: wrap; gap: var(--cds-gap-sm); align-items: center; }
.twm-tbl td.num, .twm-tbl th.num { text-align: right; }
.twm-tbl td { white-space: nowrap; }
.twm-tbl .neg { color: var(--color-bad); }
.twm-tbl .pos { color: var(--color-ok); }
.twm-tbl tr.hl td { font-weight: var(--cds-font-weight-medium); }
.twm-lead { margin: 0; font-size: var(--cds-font-size-body); max-width: 80ch; }
`;
  const st = el('style'); st.textContent = css; (document.querySelector('.tw') || document.body).prepend(st);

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
  window.addEventListener('tw-show', () => btn.setAttribute('aria-selected', String(window.twActive === 'multiple')));
  if (location.hash === '#multiple') setTimeout(() => btn.click(), 0);

  const card = (id, title, note) => { const c = el('div', 'tw-card'); c.id = id; if (title) c.append(el('h2', null, title)); if (note) { const n = el('p', 'tw-note', note); c.append(n); } return c; };
  const banner = el('div', 'tw-banner');
  banner.append(el('b', null, 'Approved analysis layer (MP005, 7 Dec 2026), outside the estimated graph. '),
    'Earnings are after-tax operating EPS with the disclosed legal charges and the 2022–23 restructuring added back, at a 16.5% tax rate (the same basis as the end-2027 price). Street multiples use Street EPS as published (Yahoo Finance for FY26 and FY27; S&P via Simply Wall St for FY28). The tax rate, the forward blend, the print buckets and the spend coding are judgments. The design was chosen after seeing the 2026 path it describes. Not investment advice.');
  const lead = el('p', 'twm-lead'); lead.id = 'mm-lead';
  // A: attribution
  const cA = card('mm-attr-card', 'Where the return came from: earnings or the multiple', null);
  const ctlA = el('div', 'twm-ctrl'); const selA = el('select', 'tw-sel'); selA.id = 'mm-attr-view'; selA.setAttribute('aria-label', 'Windows');
  [['year', 'Calendar years (trailing EPS)'], ['print', 'Print to print (trailing EPS)'], ['fwd', 'Calendar years (realised forward EPS)']].forEach(([v, t]) => selA.append(new Option(t, v)));
  ctlA.append(selA); const noteA = el('p', 'tw-note'); noteA.id = 'mm-attr-note';
  const chA = el('div', 'tw-chart'); chA.id = 'mm-attr-chart'; chA.dataset.source = 'mm_attr';
  const tbA = el('div', 'tw-table-box'); tbA.id = 'mm-attr-table'; tbA.dataset.source = 'mm_attr';
  cA.append(ctlA, noteA, chA, el('div', 'tw-legend'), tbA);
  // B: P/E path
  const cB = card('mm-pe-card', 'The multiple over time', 'Weekly. Trailing P/E is the price over the four reported quarters known at the time, stepping on each release. Realised forward P/E is the price over the next four quarters that were actually reported: perfect foresight, so it is history only and not what the market knew. Diamonds are the Street P/E on FY27 at each dated snapshot.');
  const chB = el('div', 'tw-chart'); chB.id = 'mm-pe-chart'; chB.dataset.source = 'mm_series mm_recent';
  const lgB = el('div', 'tw-legend'); lgB.id = 'mm-pe-legend';
  cB.append(chB, lgB);
  // C: recent legs + roll
  const two = el('div', 'twm-two');
  const cC = card('mm-recent-card', 'Since July: Street earnings against the price', null);
  const noteC = el('p', 'tw-note'); noteC.id = 'mm-recent-note';
  const tbC = el('div', 'tw-table-box'); tbC.id = 'mm-recent-table'; tbC.dataset.source = 'mm_recent';
  cC.append(noteC, tbC);
  const cD = card('mm-roll-card', 'The calendar roll', null);
  const noteD = el('p', 'tw-note'); noteD.id = 'mm-roll-note';
  const chD = el('div', 'tw-chart'); chD.id = 'mm-roll-chart'; chD.dataset.source = 'mm_roll'; chD.style.minHeight = '220px';
  const tbD = el('div', 'tw-table-box'); tbD.id = 'mm-roll-table'; tbD.dataset.source = 'mm_roll';
  cD.append(noteD, chD, tbD);
  two.append(cC, cD);
  // E: prints
  const cE = card('mm-prints-card', 'What re-rated the stock on its prints', null);
  const noteE = el('p', 'tw-note'); noteE.id = 'mm-prints-note';
  const twoE = el('div', 'twm-two');
  const bq = el('div'); bq.append(el('h3', null, 'By what was reported'), el('p', 'tw-note', 'Revenue growth accelerating or not (year on year) crossed with gross margin up or down (year on year).'));
  const tbEq = el('div', 'tw-table-box'); tbEq.id = 'mm-q-table'; tbEq.dataset.source = 'mm_prints'; bq.append(tbEq);
  const bg = el('div'); bg.append(el('h3', null, 'By what was guided'), el('p', 'tw-note', 'Next-quarter revenue guide growth above or below the quarter just reported, crossed with spend: the current-year capex guide raised, or next year’s spend outlook escalated.'));
  const tbEg = el('div', 'tw-table-box'); tbEg.id = 'mm-g-table'; tbEg.dataset.source = 'mm_prints'; bg.append(tbEg);
  twoE.append(bq, bg);
  const chE = el('div', 'tw-chart'); chE.id = 'mm-prints-chart'; chE.dataset.source = 'mm_prints';
  const lgE = el('div', 'tw-legend'); lgE.id = 'mm-prints-legend';
  const fitE = el('div', 'tw-table-box'); fitE.id = 'mm-fit-table'; fitE.dataset.source = 'mm_prints';
  const detE = el('details'); detE.append(el('summary', 'tw-note', 'Every print, with the guide text'));
  const allE = el('div', 'tw-table-box'); allE.id = 'mm-print-rows'; allE.dataset.source = 'mm_prints'; detE.append(allE);
  cE.append(noteE, twoE, el('h3', null, 'Day-one reaction against the revenue guide'), chE, lgE, el('h3', null, 'One regression, inputs standardised'), fitE, detE);
  // F: rates
  const cF = card('mm-rates-card', 'How the multiple has traded against the 10-year yield', 'Weekly returns outside print weeks (mostly multiple, since earnings barely move in a week) on the change in the 10-year Treasury yield. Percent per +10bp; the sign has changed with the regime.');
  const chF = el('div', 'tw-chart'); chF.id = 'mm-rates-chart'; chF.dataset.source = 'mm_rates'; chF.style.minHeight = '220px';
  const lgF = el('div', 'tw-legend'); lgF.id = 'mm-rates-legend';
  cF.append(chF, lgF);
  sec.append(banner, lead, cA, cB, two, cE, cF);

  // ---------- drawing ----------
  const on = () => window.twActive === 'multiple';
  const tip = (box) => tw.tip(box);
  const put = (box, t, ev) => { const r = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - r.left, ev.clientY - r.top); };
  const rowsOf = (id) => { const d = dash.data(id); return ok(d) ? d.data.map((r, i) => ({ ...r, _i: i })) : null; };
  const table = (heads, rows) => { const t = el('table', 'tw-table twm-tbl'); const h = el('thead'); const tr = el('tr'); heads.forEach(([x, c]) => tr.append(el('th', c || null, x))); h.append(tr); const b = el('tbody'); rows.forEach((r) => b.append(r)); t.append(h, b); return t; };
  const cls = (v) => 'num' + (v == null ? '' : v < 0 ? ' neg' : '');

  function drawLead() {
    const a = rowsOf('mm_attr'), r = rowsOf('mm_roll'), rc = rowsOf('mm_recent'), p = rowsOf('mm_prints');
    if (!a || !r || !rc || !p) return;
    const sh = a.find((x) => x.kind === 'share'), s = r.find((x) => x.kind === 'sum'), rg = rc.find((x) => x.kind === 'range'), last = r.filter((x) => x.kind === 'path').pop();
    const fit = p.find((x) => x.kind === 'fit');
    lead.replaceChildren('Across print-to-print windows since 2022, ', mark(el('b', null, Math.round(100 * sh.value) + '%'), 'mm_attr', 'value', sh._i),
      ' of the stock’s absolute moves came from the multiple. Since July the P/E on FY27 has run from ', mark(el('span', null, x1(rg.lo)), 'mm_recent', 'lo', rg._i),
      ' to ', mark(el('span', null, x1(rg.hi)), 'mm_recent', 'hi', rg._i), ' on almost unchanged Street earnings. Holding today’s ',
      mark(el('span', null, x1(s.ntm_multiple)), 'mm_roll', 'ntm_multiple', s._i), ' forward multiple, the calendar alone takes the price to ',
      mark(el('span', null, usd(last.price_at_constant_ntm_multiple, 0)), 'mm_roll', 'price_at_constant_ntm_multiple', last._i), ' by the end of 2027. On prints, what was guided explains far more of the reaction than what was reported (R² ',
      mark(el('span', null, fit.r2.toFixed(2)), 'mm_prints', 'r2', fit._i), ' against ', mark(el('span', null, fit.r2_reported_quality_only.toFixed(2)), 'mm_prints', 'r2_reported_quality_only', fit._i), ').');
  }

  function drawAttr() {
    const a = rowsOf('mm_attr'); if (!a) { const d = dash.data('mm_attr'); if (d && d.status === 'error') tw.fail(chA); return; }
    const view = selA.value, fwd = view === 'fwd';
    const rows = a.filter((r) => r.kind === view);
    const kE = fwd ? 'fwd_eps_ret' : 'eps_ret', kM = fwd ? 'fwd_multiple_ret' : 'multiple_ret';
    noteA.textContent = fwd
      ? 'Log split of each year’s price change into the change in realised forward EPS and the change in the multiple on it. Perfect foresight: it shows what multiple the price paid for the earnings that did arrive, not what the market expected. Ends at the last date with four reported quarters ahead.'
      : 'Log split of each window’s price change into the change in trailing EPS and the change in the trailing P/E; the two bars add to the price change (the tick). ' + (view === 'print' ? 'Each window runs from the close before one print’s reaction to the close before the next, so it carries that print’s earnings step.' : 'Windows start at the first date with four reported quarters on this basis (Feb 2022).');
    const lg = cA.querySelector('.tw-legend'); lg.replaceChildren();
    [[C[0], 'Earnings'], [C[1], 'Multiple'], ['var(--color-fg)', 'Price (tick)']].forEach(([c, n]) => { const s = el('span'); const w = el('i', 'tw-sw'); w.style.background = c; s.append(w, n); lg.append(s); });
    if (on()) {
      chA.replaceChildren();
      const lab = (r) => (view === 'print' ? r.window.replace('Print ', '').replace(' to latest', ' →') : r.window);
      const W = Math.max(300, chA.clientWidth), RH = view === 'print' ? 20 : 30, H = rows.length * RH + 28, lw = view === 'print' ? 92 : 120;
      const L = (v) => Math.log(1 + v);
      const vals = rows.flatMap((r) => { const e = L(r[kE]), m = L(r[kM]); return [0, e, e + m, m, L(r.price_ret)]; });
      const x = d3.scaleLinear(d3.extent(vals), [lw + 6, W - 48]).nice();
      const svg = d3.select(chA).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
      svg.append('g').selectAll('line').data(x.ticks(6)).join('line').attr('x1', x).attr('x2', x).attr('y1', 14).attr('y2', H - 4).attr('stroke', (v) => (v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
      svg.append('g').selectAll('text').data(x.ticks(6)).join('text').attr('x', x).attr('y', 10).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => d3.format('+.0%')(Math.expm1(v)));
      const t = tip(chA);
      rows.forEach((r, i) => {
        const y = 18 + i * RH, e = L(r[kE]), m = L(r[kM]), h = RH - 8;
        const g = svg.append('g');
        g.append('text').attr('x', lw).attr('y', y + h / 2).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', view === 'print' ? 10.5 : 12).attr('fill', 'var(--color-fg)').text(lab(r));
        // earnings from 0, multiple stacked from the earnings end (signs may differ: then they overlap the axis, which is the point)
        g.append('rect').attr('x', x(Math.min(0, e))).attr('width', Math.abs(x(e) - x(0))).attr('y', y).attr('height', h).attr('rx', 2).attr('fill', C[0]).attr('fill-opacity', 0.85);
        g.append('rect').attr('x', x(Math.min(e, e + m))).attr('width', Math.abs(x(e + m) - x(e))).attr('y', y + 2).attr('height', h - 4).attr('rx', 2).attr('fill', C[1]).attr('fill-opacity', 0.85);
        g.append('line').attr('x1', x(L(r.price_ret))).attr('x2', x(L(r.price_ret))).attr('y1', y - 2).attr('y2', y + h + 2).attr('stroke', 'var(--color-fg)').attr('stroke-width', 2.5);
        g.append('rect').attr('x', 0).attr('width', W).attr('y', y - 2).attr('height', RH).attr('fill', 'transparent')
          .on('mousemove', (ev) => { t.replaceChildren(el('div', 'k', r.window + ' · ' + r.from + ' to ' + r.to), el('div', null, 'Price ' + pct(r.price_ret)), el('div', null, (fwd ? 'Realised forward EPS ' : 'Trailing EPS ') + pct(r[kE])), el('div', null, 'Multiple ' + pct(r[kM]) + ' (' + x1(fwd ? r.fpe0 : r.pe0) + ' → ' + x1(fwd ? r.fpe1 : r.pe1) + ')')); put(chA, t, ev); })
          .on('mouseleave', () => { t.hidden = true; });
      });
    }
    const trs = rows.map((r) => {
      const tr = el('tr'); tr.append(el('td', null, r.window), el('td', 'tw-note', r.from + ' → ' + r.to));
      tr.append(mark(el('td', cls(r.price_ret), pct(r.price_ret)), 'mm_attr', 'price_ret', r._i), mark(el('td', cls(r[kE]), pct(r[kE])), 'mm_attr', kE, r._i), mark(el('td', cls(r[kM]), pct(r[kM])), 'mm_attr', kM, r._i));
      tr.append(mark(el('td', 'num', x1(fwd ? r.fpe0 : r.pe0)), 'mm_attr', fwd ? 'fpe0' : 'pe0', r._i), mark(el('td', 'num', x1(fwd ? r.fpe1 : r.pe1)), 'mm_attr', fwd ? 'fpe1' : 'pe1', r._i));
      return tr;
    });
    tbA.replaceChildren(table([['Window'], ['Dates'], ['Price', 'num'], [fwd ? 'Realised fwd EPS' : 'Trailing EPS', 'num'], ['Multiple', 'num'], ['P/E start', 'num'], ['P/E end', 'num']], trs));
  }

  function drawPE() {
    const s = rowsOf('mm_series'), rc = rowsOf('mm_recent');
    if (!s) { const d = dash.data('mm_series'); if (d && d.status === 'error') tw.fail(chB); return; }
    if (!on()) return;
    const pts = s.filter((r) => r.pe_ttm != null || r.pe_fwd_realised != null).map((r) => ({ ...r, d: new Date(r.week) }));
    const snaps = (rc || []).filter((r) => r.kind === 'snap' && r.pe_fy27 != null).map((r) => ({ ...r, d: new Date(r.date) }));
    chB.replaceChildren();
    const W = Math.max(300, chB.clientWidth), H = 300, mL = 40, mB = 24;
    const ys = pts.flatMap((r) => [r.pe_ttm, r.pe_fwd_realised]).concat(snaps.map((r) => r.pe_fy27)).filter((v) => v != null);
    const x = d3.scaleUtc(d3.extent(pts, (r) => r.d), [mL, W - 12]), y = d3.scaleLinear([0, d3.max(ys) * 1.05], [H - mB, 10]).nice(5);
    const svg = d3.select(chB).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 12).attr('y1', y).attr('y2', y).attr('stroke', 'var(--cds-chart-grid)');
    svg.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => v + 'x');
    svg.append('g').selectAll('text').data(x.ticks(Math.max(2, Math.floor(W / 110)))).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((d) => d3.utcFormat('%Y')(d));
    const line = (k) => d3.line().defined((r) => r[k] != null).x((r) => x(r.d)).y((r) => y(r[k]));
    svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', C[0]).attr('stroke-width', 2).attr('d', line('pe_ttm'));
    svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', C[1]).attr('stroke-width', 2).attr('stroke-dasharray', '5 3').attr('d', line('pe_fwd_realised'));
    svg.append('g').selectAll('path').data(snaps).join('path').attr('transform', (r) => `translate(${x(r.d)},${y(r.pe_fy27)})`).attr('d', d3.symbol(d3.symbolDiamond, 46)()).attr('fill', C[3]);
    lgB.replaceChildren(...[[C[0], 'Trailing P/E'], [C[1], 'Realised forward P/E (hindsight)'], [C[3], 'Street P/E on FY27']].map(([c, n]) => { const sp = el('span'); const w = el('i', 'tw-sw'); w.style.background = c; sp.append(w, n); return sp; }));
    const t = tip(chB); const hov = svg.append('line').attr('y1', 10).attr('y2', H - mB).attr('stroke', 'var(--cds-chart-axis)').attr('opacity', 0);
    svg.append('rect').attr('x', mL).attr('y', 0).attr('width', W - mL).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const [mx] = d3.pointer(ev); const r = pts[d3.bisectCenter(pts.map((p) => +p.d), +x.invert(mx))];
        hov.attr('x1', x(r.d)).attr('x2', x(r.d)).attr('opacity', 1);
        t.replaceChildren(el('div', 'k', 'Week of ' + dlab(r.week)), el('div', null, 'Price ' + usd(r.META)), el('div', null, 'Trailing P/E ' + x1(r.pe_ttm) + ' on ' + usd(r.eps_ttm)), el('div', null, 'Realised forward P/E ' + x1(r.pe_fwd_realised)), el('div', null, '10-year yield ' + (r.TNX == null ? '—' : r.TNX.toFixed(2) + '%')));
        const sn = snaps.find((q) => Math.abs(q.d - r.d) < 4 * 864e5); if (sn) t.append(el('div', null, 'Street FY27 P/E ' + x1(sn.pe_fy27) + ' (' + dlab(sn.date) + ')'));
        put(chB, t, ev);
      })
      .on('mouseleave', () => { t.hidden = true; hov.attr('opacity', 0); });
  }

  function drawRecent() {
    const rc = rowsOf('mm_recent'); if (!rc) return;
    const legs = rc.filter((r) => r.kind === 'leg'), sp = rc.find((r) => r.kind === 'split'), rg = rc.find((r) => r.kind === 'range');
    noteC.replaceChildren('Each leg splits the price change into the change in Street FY27 EPS and the change in the P/E on it. End to end (', sp.from, ' to ', sp.to, ') the price moved ',
      mark(el('span', null, pct(sp.price_ret)), 'mm_recent', 'price_ret', sp._i), ' on FY27 EPS ', mark(el('span', null, pct(sp.fy27_eps_ret)), 'mm_recent', 'fy27_eps_ret', sp._i),
      ', so the multiple ended where it started; in between it ran the full round trip. ' + rg.note + ' Legs under about 2% are within vendor noise.');
    const snaps = rc.filter((r) => r.kind === 'snap');
    const trs = legs.map((r) => {
      const tr = el('tr'); const s1 = snaps.find((q) => q.date === r.to);
      tr.append(el('td', null, dlab(r.from) + ' → ' + dlab(r.to)), mark(el('td', cls(r.price_ret), pct(r.price_ret)), 'mm_recent', 'price_ret', r._i), mark(el('td', cls(r.fy27_eps_ret), pct(r.fy27_eps_ret)), 'mm_recent', 'fy27_eps_ret', r._i), mark(el('td', cls(r.fy27_multiple_ret), pct(r.fy27_multiple_ret)), 'mm_recent', 'fy27_multiple_ret', r._i));
      const pe = el('td', 'num'); if (s1) mark(pe, 'mm_recent', 'pe_fy27', s1._i); pe.textContent = s1 ? x1(s1.pe_fy27) : '—'; tr.append(pe);
      return tr;
    });
    tbC.replaceChildren(table([['Leg'], ['Price', 'num'], ['FY27 EPS', 'num'], ['P/E on FY27', 'num'], ['P/E at end', 'num']], trs));
  }

  function drawRoll() {
    const r = rowsOf('mm_roll'); if (!r) return;
    const s = r.find((x) => x.kind === 'sum'), path = r.filter((x) => x.kind === 'path');
    const lab = path.find((x) => x.date.endsWith('09-08')), last = path[path.length - 1];
    noteD.replaceChildren('Hold today’s Street numbers (FY26 ', mark(el('span', null, usd(s.fy26)), 'mm_roll', 'fy26', s._i), ', FY27 ', mark(el('span', null, usd(s.fy27)), 'mm_roll', 'fy27', s._i), ', FY28 ',
      mark(el('span', null, usd(s.fy28)), 'mm_roll', 'fy28', s._i), ') and today’s ', mark(el('span', null, x1(s.ntm_multiple)), 'mm_roll', 'ntm_multiple', s._i), ' multiple on next-twelve-months EPS, and let only the calendar move: the twelve months ahead blend out of FY27 into FY28 (',
      mark(el('span', null, pct(s.fy28_over_fy27)), 'mm_roll', 'fy28_over_fy27', s._i), '). Back from Labor Day the price at the same multiple is ', mark(el('span', null, usd(lab.price_at_constant_ntm_multiple, 0)), 'mm_roll', 'price_at_constant_ntm_multiple', lab._i),
      '; at the end of 2027, ', mark(el('span', null, usd(last.price_at_constant_ntm_multiple, 0)), 'mm_roll', 'price_at_constant_ntm_multiple', last._i), '. Someone still pricing off FY27 would read that as a re-rating to ', mark(el('span', null, x1(last.pe_on_fy27_at_that_price)), 'mm_roll', 'pe_on_fy27_at_that_price', last._i), ' FY27 earnings. The NTM blend weights each fiscal year by the share of its days ahead (a judgment).');
    if (on()) {
      chD.replaceChildren();
      const pts = path.map((p) => ({ ...p, d: new Date(p.date) }));
      const W = Math.max(280, chD.clientWidth), H = 220, mL = 48, mB = 24;
      const x = d3.scaleUtc(d3.extent(pts, (p) => p.d), [mL, W - 14]), y = d3.scaleLinear([s.price * 0.95, d3.max(pts, (p) => p.price_at_constant_ntm_multiple) * 1.02], [H - mB, 10]).nice(4);
      const svg = d3.select(chD).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
      svg.append('g').selectAll('line').data(y.ticks(4)).join('line').attr('x1', mL).attr('x2', W - 14).attr('y1', y).attr('y2', y).attr('stroke', 'var(--cds-chart-grid)');
      svg.append('g').selectAll('text').data(y.ticks(4)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => '$' + v);
      svg.append('g').selectAll('text').data(x.ticks(Math.max(2, Math.floor(W / 90)))).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((d) => d3.utcFormat('%b %y')(d));
      svg.append('line').attr('x1', mL).attr('x2', W - 14).attr('y1', y(s.price)).attr('y2', y(s.price)).attr('stroke', 'var(--color-fg-muted)').attr('stroke-dasharray', '4 3');
      svg.append('text').attr('x', W - 16).attr('y', y(s.price) + 14).attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text('price today ' + usd(s.price));
      svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', C[0]).attr('stroke-width', 2.2).attr('d', d3.line().x((p) => x(p.d)).y((p) => y(p.price_at_constant_ntm_multiple)));
      if (lab) { svg.append('line').attr('x1', x(new Date(lab.date))).attr('x2', x(new Date(lab.date))).attr('y1', 10).attr('y2', H - mB).attr('stroke', 'var(--cds-chart-axis)').attr('stroke-dasharray', '2 3'); svg.append('text').attr('x', x(new Date(lab.date)) - 4).attr('y', 20).attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text('Labor Day'); }
      const t = tip(chD);
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (p) => x(p.d)).attr('cy', (p) => y(p.price_at_constant_ntm_multiple)).attr('r', 3).attr('fill', C[0])
        .on('mousemove', (ev, p) => { t.replaceChildren(el('div', 'k', dlab(p.date)), el('div', null, 'NTM EPS ' + usd(p.ntm_eps)), el('div', null, 'Price at ' + x1(s.ntm_multiple) + ': ' + usd(p.price_at_constant_ntm_multiple, 0) + ' (' + pct(p.drift_vs_today) + ')'), el('div', null, 'That price on FY27: ' + x1(p.pe_on_fy27_at_that_price))); put(chD, t, ev); })
        .on('mouseleave', () => { t.hidden = true; });
    }
    const keep = path.filter((p) => /-(01-01|04-01|07-01|09-08|10-01)$/.test(p.date) || p === path[0] || p === last);
    tbD.replaceChildren(table([['Date'], ['NTM EPS', 'num'], ['Price at today’s multiple', 'num'], ['vs today', 'num'], ['As a P/E on FY27', 'num']], keep.map((p) => {
      const tr = el('tr', p === lab ? 'hl' : null); tr.append(el('td', null, dlab(p.date)), mark(el('td', 'num', usd(p.ntm_eps)), 'mm_roll', 'ntm_eps', p._i), mark(el('td', 'num', usd(p.price_at_constant_ntm_multiple, 0)), 'mm_roll', 'price_at_constant_ntm_multiple', p._i), mark(el('td', cls(p.drift_vs_today), pct(p.drift_vs_today)), 'mm_roll', 'drift_vs_today', p._i), mark(el('td', 'num', x1(p.pe_on_fy27_at_that_price)), 'mm_roll', 'pe_on_fy27_at_that_price', p._i)); return tr;
    })));
  }

  const FEAT = { rev_accel_pp: 'Revenue growth acceleration (reported)', gm_yoy_pp: 'Gross margin change (reported)', rev_guide_accel_pp: 'Revenue guide vs growth just reported', capex_rev_pct: 'Current-year capex guide revision', next_year_escalation: 'Next-year spend escalated (coded)' };
  function drawPrints() {
    const p = rowsOf('mm_prints'); if (!p) { const d = dash.data('mm_prints'); if (d && d.status === 'error') tw.fail(chE); return; }
    const prints = p.filter((r) => r.kind === 'print'), gb = p.filter((r) => r.kind === 'guide_bucket'), qb = p.filter((r) => r.kind === 'quality_bucket'), fit = p.filter((r) => r.kind === 'fit');
    const f0 = fit[0];
    noteE.replaceChildren(mark(el('span', null, String(f0.n)), 'mm_prints', 'n', f0._i), ' releases, Q2 22 to Q3 26. Reaction is the stock’s move net of the Nasdaq-100 times its beta, on the session after the release and over 20 sessions. Reported quality alone explains almost none of the day-one move (R² ',
      mark(el('span', null, f0.r2_reported_quality_only.toFixed(2)), 'mm_prints', 'r2_reported_quality_only', f0._i), '); adding what Meta guided lifts it to ', mark(el('span', null, f0.r2.toFixed(2)), 'mm_prints', 'r2', f0._i),
      '. Small sample, one regime: read directions, not decimals. The revenue guide sits below the growth just reported at most prints because Meta guides conservatively; the correlation does not depend on where that line is drawn.');
    const btab = (rows, key) => table([['Bucket'], ['Prints', 'num'], ['Day 1', 'num'], ['20 days', 'num'], ['Up on day 1', 'num']], rows.map((r) => {
      const tr = el('tr'); tr.append(el('td', null, r[key]), mark(el('td', 'num', String(r.n)), 'mm_prints', 'n', r._i), mark(el('td', cls(r.ar_1d_mean), pct(r.ar_1d_mean)), 'mm_prints', 'ar_1d_mean', r._i), mark(el('td', cls(r.ar_20d_mean), pct(r.ar_20d_mean)), 'mm_prints', 'ar_20d_mean', r._i), mark(el('td', 'num', Math.round(100 * r.hit_1d) + '%'), 'mm_prints', 'hit_1d', r._i)); return tr;
    }));
    tbEq.replaceChildren(btab(qb, 'guide_bucket')); tbEg.replaceChildren(btab(gb, 'guide_bucket'));
    fitE.replaceChildren(table([['Input'], ['Day-1 move per 1 sd', 'num'], ['Correlation', 'num']], fit.map((r) => {
      const tr = el('tr'); tr.append(el('td', null, FEAT[r.feature] || r.feature), mark(el('td', cls(r.coef), pct(r.coef)), 'mm_prints', 'coef', r._i), mark(el('td', cls(r.corr), (r.corr >= 0 ? '+' : '−') + Math.abs(r.corr).toFixed(2)), 'mm_prints', 'corr', r._i)); return tr;
    })));
    if (on()) {
      chE.replaceChildren();
      const pts = prints.filter((r) => r.rev_guide_accel_pp != null);
      const W = Math.max(280, chE.clientWidth), H = 280, mL = 44, mB = 30;
      const x = d3.scaleLinear(d3.extent(pts, (r) => r.rev_guide_accel_pp), [mL + 8, W - 14]).nice(), y = d3.scaleLinear(d3.extent(pts, (r) => r.ar_1d), [H - mB, 12]).nice();
      const svg = d3.select(chE).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
      svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 14).attr('y1', y).attr('y2', y).attr('stroke', (v) => (v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
      svg.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => d3.format('+.0%')(v));
      svg.append('g').selectAll('text').data(x.ticks(6)).join('text').attr('x', x).attr('y', H - 14).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => (v > 0 ? '+' : '') + v + 'pp');
      svg.append('text').attr('x', W - 14).attr('y', H - 1).attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text('next-quarter revenue guide growth minus growth just reported');
      svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 12).attr('y2', H - mB).attr('stroke', 'var(--cds-chart-axis)').attr('stroke-dasharray', '3 3');
      const t = tip(chE);
      svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (r) => x(r.rev_guide_accel_pp)).attr('cy', (r) => y(r.ar_1d)).attr('r', 6)
        .attr('fill', (r) => (r.spend_up ? C[1] : C[0])).attr('fill-opacity', 0.85).attr('stroke', 'var(--color-panel)')
        .on('mousemove', (ev, r) => { t.replaceChildren(el('div', 'k', r.q + ' · released ' + r.release), el('div', null, 'Day 1 ' + pct(r.ar_1d) + ' · 20 days ' + pct(r.ar_20d)), el('div', null, 'Revenue guide vs growth ' + pp(r.rev_guide_accel_pp)), el('div', null, 'Capex guide ' + pct(r.capex_rev_pct / 100) + (r.next_year_escalation ? ' · next-year spend escalated' : '')), el('div', null, 'Reported: revenue accel ' + pp(r.rev_accel_pp) + ', gross margin ' + pp(r.gm_yoy_pp))); put(chE, t, ev); })
        .on('mouseleave', () => { t.hidden = true; });
      lgE.replaceChildren(...[[C[0], 'Spend steady'], [C[1], 'Spend raised or next year escalated']].map(([c, n]) => { const sp = el('span'); const w = el('i', 'tw-sw'); w.style.background = c; sp.append(w, n); return sp; }));
    }
    allE.replaceChildren(table([['Quarter'], ['Released'], ['Day 1', 'num'], ['20 days', 'num'], ['Rev accel', 'num'], ['GM yoy', 'num'], ['Rev guide vs growth', 'num'], ['Capex guide', 'num'], ['Expense guide ex legal', 'num'], ['Guide note']], prints.slice().reverse().map((r) => {
      const tr = el('tr'); tr.append(el('td', null, r.q), el('td', null, r.release), mark(el('td', cls(r.ar_1d), pct(r.ar_1d)), 'mm_prints', 'ar_1d', r._i), mark(el('td', cls(r.ar_20d), pct(r.ar_20d)), 'mm_prints', 'ar_20d', r._i),
        mark(el('td', cls(r.rev_accel_pp), pp(r.rev_accel_pp)), 'mm_prints', 'rev_accel_pp', r._i), mark(el('td', cls(r.gm_yoy_pp), pp(r.gm_yoy_pp)), 'mm_prints', 'gm_yoy_pp', r._i), mark(el('td', cls(r.rev_guide_accel_pp), pp(r.rev_guide_accel_pp)), 'mm_prints', 'rev_guide_accel_pp', r._i),
        mark(el('td', 'num', pct(r.capex_rev_pct / 100)), 'mm_prints', 'capex_rev_pct', r._i), mark(el('td', 'num', pct(r.exp_rev_xlegal_pct / 100)), 'mm_prints', 'exp_rev_xlegal_pct', r._i));
      const nt = el('td', 'tw-note'); nt.style.whiteSpace = 'normal'; nt.style.minWidth = '18rem'; const u = tw.safeUrl(r.source);
      nt.append((r.guide_note || '').replace(/^\[A\]\s*/, '') + ' ');
      if (u) { const a = el('a', 'tw-link', 'release'); a.href = u; a.target = '_blank'; a.rel = 'noopener noreferrer'; nt.append(a); }
      tr.append(nt); return tr;
    })));
  }

  function drawRates() {
    const r = rowsOf('mm_rates'); if (!r || !on()) return;
    const rows = r.filter((x) => x.period !== 'all');
    chF.replaceChildren();
    const W = Math.max(280, chF.clientWidth), H = 220, mL = 44, mB = 24;
    const x0 = d3.scaleBand(rows.map((x) => x.period), [mL, W - 10]).padding(0.25), x1b = d3.scaleBand(['meta', 'qqq'], [0, x0.bandwidth()]).padding(0.1);
    const v = rows.flatMap((x) => [x.meta_pct_per_10bp, x.qqq_pct_per_10bp, 0]);
    const y = d3.scaleLinear(d3.extent(v), [H - mB, 10]).nice(4);
    const svg = d3.select(chF).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    svg.append('g').selectAll('line').data(y.ticks(4)).join('line').attr('x1', mL).attr('x2', W - 10).attr('y1', y).attr('y2', y).attr('stroke', (q) => (q === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
    svg.append('g').selectAll('text').data(y.ticks(4)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((q) => (q > 0 ? '+' : '') + q + '%');
    svg.append('g').selectAll('text').data(rows).join('text').attr('x', (x) => x0(x.period) + x0.bandwidth() / 2).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((x) => x.period);
    const t = tip(chF);
    [['meta', 'meta_pct_per_10bp', C[0]], ['qqq', 'qqq_pct_per_10bp', 'var(--cds-chart-muted)']].forEach(([k, f, c]) => svg.append('g').selectAll('rect').data(rows).join('rect')
      .attr('x', (x) => x0(x.period) + x1b(k)).attr('width', x1b.bandwidth()).attr('y', (x) => Math.min(y(0), y(x[f]))).attr('height', (x) => Math.abs(y(x[f]) - y(0))).attr('rx', 2).attr('fill', c)
      .on('mousemove', (ev, x) => { t.replaceChildren(el('div', 'k', x.period + ' · ' + x.n_weeks + ' weeks'), el('div', null, 'META ' + (x.meta_pct_per_10bp >= 0 ? '+' : '') + x.meta_pct_per_10bp.toFixed(2) + '% per +10bp (corr ' + x.corr.toFixed(2) + ')'), el('div', null, 'Nasdaq-100 ' + (x.qqq_pct_per_10bp >= 0 ? '+' : '') + x.qqq_pct_per_10bp.toFixed(2) + '%')); put(chF, t, ev); })
      .on('mouseleave', () => { t.hidden = true; }));
    const all = r.find((x) => x.period === 'all');
    lgF.replaceChildren(...[[C[0], 'META'], ['var(--cds-chart-muted)', 'Nasdaq-100 (QQQ)']].map(([c, n]) => { const sp = el('span'); const w = el('i', 'tw-sw'); w.style.background = c; sp.append(w, n); return sp; }),
      el('span', null, 'Whole sample: '), mark(el('span', null, (all.meta_pct_per_10bp >= 0 ? '+' : '') + all.meta_pct_per_10bp.toFixed(2) + '%'), 'mm_rates', 'meta_pct_per_10bp', all._i));
  }

  selA.addEventListener('change', () => { try { drawAttr(); } catch (e) { console.error('multiple tab', e); } });
  const all = () => [drawLead, drawAttr, drawPE, drawRecent, drawRoll, drawPrints, drawRates].forEach((f) => { try { f(); } catch (e) { console.error('multiple tab: ' + f.name, e); } });
  dash.onData(all); window.addEventListener('tw-show', () => { if (on()) all(); });
})();
