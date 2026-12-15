/* Scenarios view, template v2 (2026-11-30). Needs whatif_engine.js (window.TwinWhatIf) and front.js (styles, twfNum).
   Datasets: whatif (posterior draws + edges from twin/export_whatif.py), whatif_presets (server-side full re-runs),
   tornado (which drivers to put on sliders, with plain names), attribution (detail). Builds the #whatif section itself.
   Reader-entered what-ifs are plain code, not dataset figures. */
(() => {
  const W = window.TwinWhatIf;
  const C = dash.colors;
  let model = null, base = null, baseVps = null, loadedFrom = null, names = {}, sliders = [];
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const money = (v) => !isFinite(v) ? '—' : (v < 0 ? '−' : '') + (Math.abs(v) >= 1000 ? '$' + (Math.abs(v) / 1000).toFixed(1) + 'bn' : '$' + Math.abs(v).toFixed(0) + 'm');
  const usd = (v) => !isFinite(v) ? '—' : '$' + v.toFixed(0);
  const pct = (a, b) => !isFinite(a) || !isFinite(b) || b === 0 ? '—' : ((a / b - 1) * 100 >= 0 ? '+' : '') + ((a / b - 1) * 100).toFixed(1) + '%';
  const short = (n) => n.split(':').slice(1).join(':');
  const COMMON = { 'revenue.total': 'Revenue', op_income: 'Operating income', fcf: 'Free cash flow', ocf: 'Operating cash flow', adj_ebitda: 'Adj. EBITDA',
    contribution_profit: 'Contribution profit', net_income: 'Net income', net_cash: 'Net cash', opex: 'Operating expenses', 'opex.total': 'Total costs and expenses',
    gross_profit: 'Gross profit', capex: 'Capex', 'capex.total': 'Capex', sbc: 'Stock comp', 'sbc.total': 'Stock comp', eps_diluted: 'Diluted EPS' };
  const human = (s) => s.replace(/[._]+/g, ' ').replace(/^\w/, (c) => c.toUpperCase());
  const nm = (n) => names[short(n)] || COMMON[short(n)] || human(short(n));
  const card = (id, title, note) => { const c = el('div', 'tw-card'); if (id) c.id = id; if (title) c.append(el('h2', null, title)); if (note) c.append(el('p', 'tw-note', note)); return c; };

  // ---------- shell ----------
  const sec = document.getElementById('whatif');
  const ui = {};
  if (sec && !sec.dataset.twf) {
    sec.dataset.twf = '1';
    const top = card('wi-sliders-card', 'Move the drivers that matter', 'The five drivers that move value per share most, each shocked against its drawn path from the first forecast quarter. Every identity downstream is recomputed on each of the posterior draws, and cost lines that follow a driver re-run their rule. Other behavioural reactions stay at their drawn paths; the full re-runs below re-simulate everything.');
    ui.meta = el('p', 'tw-note'); ui.meta.id = 'wi-meta';
    ui.status = el('p', 'tw-note', 'Loading posterior draws…'); ui.status.id = 'wi-status';
    ui.sl = el('div'); ui.sl.id = 'wi-sl'; ui.sl.style.display = 'grid'; ui.sl.style.gap = '6px';
    const adv = el('details'); adv.append(el('summary', 'tw-note', 'Any other driver'));
    const row = el('div', 'tw-row'); row.style.justifyContent = 'flex-start';
    ui.node = el('select', 'tw-sel'); ui.node.id = 'wi-node'; ui.node.setAttribute('aria-label', 'Driver');
    ui.mode = el('select', 'tw-sel'); ui.mode.id = 'wi-mode'; ui.mode.setAttribute('aria-label', 'Change');
    [['pct', '% vs drawn path'], ['growth_yoy', 'y/y growth set to']].forEach(([v, t]) => ui.mode.append(new Option(t, v)));
    ui.val = el('input', 'tw-sel'); ui.val.id = 'wi-val'; ui.val.type = 'number'; ui.val.step = '0.5'; ui.val.value = '0'; ui.val.style.width = '6em'; ui.val.setAttribute('aria-label', 'Value in percent');
    ui.from = el('select', 'tw-sel'); ui.from.id = 'wi-from'; ui.from.setAttribute('aria-label', 'From quarter');
    row.append(ui.node, ui.mode, ui.val, el('span', 'tw-note', '% from'), ui.from); adv.append(row);
    const reset = el('button', 'twf-link', 'Reset to the base case'); reset.type = 'button';
    reset.addEventListener('click', () => { sliders.forEach((s) => { s.input.value = '0'; s.out.textContent = '0%'; }); ui.val.value = '0'; run(); });
    top.append(ui.meta, ui.status, ui.sl, adv, reset);
    const res = card('wi-res', 'What follows', null);
    ui.vchart = el('div', 'tw-chart'); ui.vchart.id = 'wi-vchart'; ui.vchart.style.minHeight = '120px';
    ui.vtab = el('tbody'); ui.vtab.id = 'wi-vps';
    const vt = el('table', 'tw-table'); const vh = el('thead'); const vr = el('tr'); ['Value per share', 'Base', 'Scenario', 'Change'].forEach((h, i) => vr.append(el('th', i ? 'num' : null, h))); vh.append(vr); vt.append(vh, ui.vtab);
    ui.out = el('tbody'); ui.out.id = 'wi-out';
    const ot = el('table', 'tw-table'); const oh = el('thead'); const or = el('tr'); ['Line', 'FY', 'Base', 'Scenario', 'Change'].forEach((h, i) => or.append(el('th', i > 1 ? 'num' : null, h))); oh.append(or); ot.append(oh, ui.out);
    ui.moved = el('ul', 'tw-detail-list'); ui.moved.id = 'wi-moved';
    const grid = el('div', 'twf-two');
    const a = el('div'); a.append(ui.vchart, vt); const b = el('div'); b.append(ot, el('h3', null, 'What else moved, FY28'), ui.moved);
    grid.append(a, b); res.append(grid);
    const pre = card('wi-presets-card', 'Full re-simulations of the debates', 'Server-side runs with every behavioural rule re-simulated: the reference for questions the in-browser panel cannot answer.');
    const pt = el('table', 'tw-table'); pt.id = 'wi-presets'; pt.dataset.source = 'whatif_presets';
    const ph = el('thead'); const pr = el('tr'); ['Preset', 'Output', 'p10', 'Median', 'p90'].forEach((h, i) => pr.append(el('th', i > 1 ? 'num' : null, h))); ph.append(pr); ui.pre = el('tbody'); pt.append(ph, ui.pre);
    const pbox = el('div', 'tw-table-box'); pbox.append(pt); pre.append(pbox);
    const att = card('va-card', 'Share of each output\'s spread one driver explains', 'First-order sensitivity across posterior draws. Cost lines are measured as intensity to the line they follow and are left out of the revenue panels; drivers that move together overlap, so shares need not add to 100%.');
    ui.va = el('div', 'tw-cards'); ui.va.id = 'va-box'; ui.va.dataset.source = 'attribution'; att.append(ui.va);
    sec.replaceChildren(top, res, pre, att);
  }

  function setup(spec) {
    model = new W.Model(spec); base = model.base; loadedFrom = spec;
    baseVps = spec.valuation ? model.valuePerShare(base) : null;
    ui.node.replaceChildren(new Option('Pick a driver…', ''), ...Object.keys(spec.nodes).filter((n) => spec.nodes[n].kind === 'driver').sort((a, b) => nm(a).localeCompare(nm(b))).map((n) => new Option(nm(n), n)));
    ui.from.replaceChildren(...spec.quarters.map((q, i) => (i >= spec.first_forecast ? new Option(q, String(i)) : null)).filter(Boolean));
    ui.meta.textContent = `${spec.draws} posterior draws (stratified on value per share) from run ${spec.run_id}; quarters to ${spec.quarters[spec.quarters.length - 1]}.`;
    buildSliders(spec);
    run();
  }
  function buildSliders(spec) {
    const td = dash.data('tornado');
    ui.slReady = !!(td && td.status === 'ok');
    const picks = (td && td.status === 'ok' ? td.data : []).map((r) => spec.entity + ':' + r.node).filter((n) => spec.nodes[n] && spec.nodes[n].kind === 'driver').slice(0, 5);
    ui.sl.replaceChildren(); sliders = [];
    if (!picks.length) { ui.sl.append(el('p', 'tw-empty', 'No ranked drivers for this twin yet: use "Any other driver".')); return; }
    picks.forEach((n) => {
      const r = el('div', 'twf-slider');
      const id = 'wi-s-' + short(n).replace(/[^a-z0-9]/gi, '-');
      const lab = el('label', null, nm(n)); lab.htmlFor = id;
      const inp = el('input'); inp.type = 'range'; inp.min = '-20'; inp.max = '20'; inp.step = '1'; inp.value = '0'; inp.id = id;
      const out = el('output', null, '0%');
      let raf = 0;
      inp.addEventListener('input', () => { out.textContent = (+inp.value > 0 ? '+' : '') + inp.value + '%'; cancelAnimationFrame(raf); raf = requestAnimationFrame(run); });
      r.append(lab, inp, out); ui.sl.append(r); sliders.push({ node: n, input: inp, out });
    });
  }

  function fyMedian(v, node, y) { const a = v[node] && W.fySum(model, v[node], y); return a ? W.quantile(a, 0.5) : NaN; }
  function rangeChart(box, b, s) {
    box.replaceChildren();
    const q = (arr) => [0.1, 0.5, 0.9].map((p) => W.quantile(arr, p));
    const rows = [['Base', q(b), 'var(--cds-chart-muted)'], ['Scenario', q(s), C[0]]];
    const WW = Math.max(280, box.clientWidth), H = 96;
    const lo = Math.min(rows[0][1][0], rows[1][1][0]), hi = Math.max(rows[0][1][2], rows[1][1][2]);
    const x = d3.scaleLinear([lo, hi], [70, WW - 50]).nice();
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${WW} ${H}`);
    svg.append('g').selectAll('text').data(x.ticks(4)).join('text').attr('x', x).attr('y', H - 4).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => '$' + d3.format(',.0f')(v));
    rows.forEach(([n, [a, m, c], col], i) => {
      const y = 18 + i * 30;
      svg.append('text').attr('x', 62).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 12).attr('fill', 'var(--color-fg)').text(n);
      svg.append('line').attr('x1', x(a)).attr('x2', x(c)).attr('y1', y).attr('y2', y).attr('stroke', col).attr('stroke-width', 8).attr('stroke-linecap', 'round').attr('stroke-opacity', 0.45);
      svg.append('circle').attr('cx', x(m)).attr('cy', y).attr('r', 5).attr('fill', col === C[0] ? C[0] : 'var(--color-fg-muted)');
      svg.append('text').attr('x', x(c) + 8).attr('y', y).attr('dy', '0.32em').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text('$' + d3.format(',.0f')(m));
    });
  }
  function run() {
    if (!model) return;
    const spec = loadedFrom, ov = [];
    sliders.forEach((s) => { const v = +s.input.value; if (v) ov.push({ node: s.node, mode: 'pct', value: v / 100, from: spec.first_forecast }); });
    const av = parseFloat(ui.val.value) / 100;
    if (ui.node.value && isFinite(av) && (av !== 0 || ui.mode.value === 'growth_yoy')) ov.push({ node: ui.node.value, mode: ui.mode.value, value: av, from: parseInt(ui.from.value, 10) });
    const v = model.run(ov);
    const E = spec.entity, years = [2027, 2028, 2030];
    const outs = [['revenue.total', 'Revenue'], ['adj_ebitda', 'Adj. EBITDA'], ['op_income', 'Operating income'], ['fcf', 'Free cash flow']].filter(([n]) => v[E + ':' + n]);
    ui.out.replaceChildren();
    outs.forEach(([n, lab]) => years.forEach((y) => {
      const b = fyMedian(base, E + ':' + n, y), s = fyMedian(v, E + ':' + n, y);
      if (!isFinite(b)) return;
      const tr = el('tr'); tr.append(el('td', null, lab), el('td', null, 'FY' + String(y).slice(2)), el('td', 'num', money(b)), el('td', 'num', money(s)), el('td', 'num' + (Math.abs(s / b - 1) > 0.0005 ? '' : ' tw-note'), pct(s, b)));
      ui.out.append(tr);
    }));
    ui.vtab.replaceChildren();
    if (baseVps) {
      const sv = model.valuePerShare(v);
      [[0.1, '10th percentile'], [0.5, 'Median'], [0.9, '90th percentile']].forEach(([p, lab]) => {
        const tr = el('tr'); const b = W.quantile(baseVps, p), s = W.quantile(sv, p);
        tr.append(el('td', null, lab), el('td', 'num', usd(b)), el('td', 'num', usd(s)), el('td', 'num', pct(s, b))); ui.vtab.append(tr);
      });
      if (window.twActive === 'whatif') rangeChart(ui.vchart, baseVps, sv);
    }
    const moved = [];
    const shocked = new Set(ov.map((o) => o.node));
    Object.keys(spec.nodes).forEach((n) => {
      if (shocked.has(n) || spec.nodes[n].kind === 'driver') return;
      const b = fyMedian(base, n, 2028), s = fyMedian(v, n, 2028);
      if (isFinite(b) && isFinite(s) && Math.abs(b) > 1e-9 && Math.abs(s / b - 1) > 0.005) moved.push([nm(n), s / b - 1]);
    });
    moved.sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
    ui.moved.replaceChildren();
    if (!moved.length) ui.moved.append(el('li', 'tw-note', ov.length ? 'Nothing else moved by more than 0.5% in FY28.' : 'No change yet: this is the drawn base case.'));
    moved.slice(0, 12).forEach(([n, d]) => ui.moved.append(el('li', null, `${n}  ${(d * 100 >= 0 ? '+' : '') + (d * 100).toFixed(1)}%`)));
  }

  function drawPresets() {
    const d = dash.data('whatif_presets');
    if (d.status === 'error') return tw.fail(ui.pre);
    if (d.status !== 'ok') return;
    const rows = Array.isArray(d.data) ? d.data : (d.data && d.data.rows) || [];
    ui.pre.replaceChildren();
    rows.forEach((r, i) => {
      const tr = el('tr');
      tr.append(el('td', null, r.preset), el('td', null, r.label));
      ['p10', 'p50', 'p90'].forEach((f) => { const td = el('td', 'num', r.unit === 'usd' ? usd(r[f]) : money(r[f])); td.dataset.source = 'whatif_presets'; td.dataset.field = f; td.dataset.row = String(i); tr.append(td); });
      ui.pre.append(tr);
    });
  }
  function drawAttribution() {
    const d = dash.data('attribution');
    if (d.status === 'error') return tw.fail(ui.va);
    if (d.status !== 'ok') return;
    ui.va.replaceChildren();
    [...new Set(d.data.map((r) => r.output))].forEach((o) => {
      const c = el('div', 'tw-card'); c.append(el('h3', null, o));
      d.data.map((r, i) => ({ r, i })).filter((x) => x.r.output === o).slice(0, 6).forEach((x) => {
        const row = el('div', 'tw-row');
        const lab = el('span', null, x.r.label); lab.title = x.r.feature;
        const s = el('span', 'num', (100 * x.r.S).toFixed(0) + '%'); s.dataset.source = 'attribution'; s.dataset.field = 'S'; s.dataset.row = String(x.i);
        row.append(lab, s); c.append(row);
      });
      ui.va.append(c);
    });
  }
  function collectNames() {
    [['tornado'], ['attribution']].forEach(([id]) => { const d = dash.data(id); if (d && d.status === 'ok') d.data.forEach((r) => { if (r.node && r.label) names[r.node] = r.label; }); });
  }

  if (!sec) return;
  ['change'].forEach((ev) => { ui.node.addEventListener(ev, run); ui.mode.addEventListener(ev, run); ui.from.addEventListener(ev, run); });
  ui.val.addEventListener('input', run);
  dash.onData(() => {
    [drawPresets, drawAttribution].forEach((f) => { try { f(); } catch (e) { console.error('scenarios: ' + f.name, e); } });
    try {
      collectNames();
      const d = dash.data('whatif');
      if (d.status !== 'ok') { ui.status.textContent = d.status === 'loading' ? 'Loading posterior draws…' : d.status === 'error' ? 'The draws could not be loaded.' : ''; return; }
      ui.status.textContent = '';
      const td = dash.data('tornado');
      if (d.data && d.data.nodes && (d.data !== loadedFrom || (td.status === 'ok' && !ui.slReady))) setup(d.data);
    } catch (e) { ui.status.textContent = 'The scenario engine stopped: ' + e.message; console.error('scenarios', e); }
  });
  window.addEventListener('tw-show', () => { if (window.twActive === 'whatif' && model) run(); });
})();
