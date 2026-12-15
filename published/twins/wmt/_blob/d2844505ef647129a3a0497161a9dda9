
(() => {
  const pc = (v) => (v == null || !isFinite(v) ? 'n/m' : d3.format('+.1%')(v));
  const ym = (d) => String(d).slice(0, 7);
  const LABEL = { yoy: 'YoY', qoq: 'QoQ', stack2: '2-yr stack', stack3: '3-yr stack', value: 'Level' };
  const els = { m: document.getElementById('gr-measure'), g: document.getElementById('gr-group'), s: document.getElementById('gr-span'), q: document.getElementById('gr-q') };
  let picked = null;
  const td = (txt, cls) => { const c = document.createElement('td'); c.textContent = txt; if (cls) c.className = cls; return c; };
  const sign = (v) => (v == null || !isFinite(v) ? 'num twg-nm' : v < 0 ? 'num twg-neg' : 'num');

  function drawNow() {
    const gn = dash.data('growth_now'); const tb = document.querySelector('#gr-now-table tbody');
    if (gn.status === 'error') { tw.fail(tb); return; }
    if (!tw.ready(gn)) return;
    const rows = gn.data;
    document.getElementById('gr-now').hidden = !rows.length;
    if (!rows.length) return;
    const qs = [...new Set(rows.map((r) => r.quarter))];
    document.getElementById('gr-now-qh').textContent = 'Nowcast' + (qs.length === 1 ? ' ' + tw.qlabel(qs[0]) : '');
    tb.replaceChildren(...rows.map((r) => {
      const tr = document.createElement('tr'); tr.dataset.key = r.metric;
      tr.append(td(r.label + (qs.length > 1 ? ' · ' + tw.qlabel(r.quarter) : '')), td(tw.f(r.unit, r.value), 'num'), td(pc(r.qoq), sign(r.qoq)), td(pc(r.yoy), sign(r.yoy)), td(r.yoy_range, 'num twg-nm'), td(pc(r.stack2), sign(r.stack2)), td(pc(r.stack3), sign(r.stack3)), td(pc(r.last_yoy) + (r.last_quarter ? ' (' + tw.qlabel(r.last_quarter) + ')' : ''), sign(r.last_yoy)));
      tr.addEventListener('click', () => { picked = 'Driver tree|' + String(r.metric).split('@')[0]; els.g.value = 'Driver tree'; document.getElementById('tab-growthrates').click(); });
      return tr;
    }));
  }
  document.getElementById('gr-now-more').addEventListener('click', () => document.getElementById('tab-growthrates').click());

  function items(gl) {
    const m = new Map();
    gl.forEach((r) => { const k = r.group + '|' + r.key; if (!m.has(k)) m.set(k, { id: k, key: r.key, group: r.group, label: r.label, unit: r.unit, order: r.order, rows: [] }); m.get(k).rows.push(r); });
    return [...m.values()].sort((a, b) => a.order - b.order || a.label.localeCompare(b.label));
  }
  function drawGrid() {
    const gl = dash.data('growth_lines'); const box = document.getElementById('gr-grid');
    if (gl.status === 'error') return tw.fail(box);
    if (!tw.ready(gl) || window.twActive !== 'growthrates') return;
    const all = items(gl.data);
    const RANK = ['Reported history', 'Driver tree', 'Reported financials', 'Unit economics', 'Datapoints'];
    const groups = [...new Set(all.map((i) => i.group))].sort((a, b) => RANK.indexOf(a) - RANK.indexOf(b));
    if (els.g.options.length !== groups.length) {
      const cur = els.g.value;
      els.g.replaceChildren(...groups.map((g) => new Option(g + ' (' + all.filter((i) => i.group === g).length + ')', g)));
      els.g.value = groups.includes(cur) ? cur : groups[0];
    }
    const meas = els.m.value, q = els.q.value.trim().toLowerCase();
    const list = all.filter((i) => i.group === els.g.value && (!q || i.label.toLowerCase().includes(q) || i.key.toLowerCase().includes(q)));
    const rows = list.flatMap((i) => i.rows);
    const nc = dash.data('nowcast');
    const anchor = tw.ready(nc) && nc.data.length ? nc.data.map((r) => ym(r.quarter)).sort().pop() : null;
    let cols = [...new Set(rows.map((r) => ym(r.quarter)))].sort();
    if (els.s.value !== 'all') { const upto = anchor && cols.includes(anchor) ? cols.indexOf(anchor) + 1 : cols.length; cols = cols.slice(Math.max(0, upto - +els.s.value), upto); }
    const fut = new Set(rows.filter((r) => r.basis === 'nowcast' || r.basis === 'forecast').map((r) => ym(r.quarter)));
    const tbl = document.createElement('table'); tbl.className = 'tw-table twg-tbl';
    const hr = document.createElement('tr'); const h0 = document.createElement('th'); h0.textContent = 'Line item · ' + LABEL[meas]; hr.append(h0);
    cols.forEach((c) => { const th = document.createElement('th'); th.className = 'num' + (fut.has(c) ? ' twg-f' : ''); th.textContent = tw.qlabel(c + '-28') + (fut.has(c) ? ' e' : ''); hr.append(th); });
    const th = document.createElement('thead'); th.append(hr); tbl.append(th);
    const tb = document.createElement('tbody');
    if (!list.length) { const tr = document.createElement('tr'); tr.append(td('No line items match.')); tb.append(tr); }
    list.forEach((i) => {
      const by = new Map(i.rows.map((r) => [ym(r.quarter), r]));
      const tr = document.createElement('tr'); if (i.id === picked) tr.className = 'is-sel';
      const c0 = td(i.label); c0.title = i.key; tr.append(c0);
      cols.forEach((c) => {
        const r = by.get(c); const v = r ? r[meas] : null;
        let cls = meas === 'value' ? 'num' : sign(v);
        if (r && r.basis !== 'reported') cls += r.basis === 'twin' || r.basis === 'third-party' || r.basis === 'derived' ? ' twg-est' : '';
        if (fut.has(c)) cls += ' twg-f';
        tr.append(td(r == null ? '' : meas === 'value' ? tw.f(i.unit, v) : pc(v), cls));
      });
      tr.addEventListener('click', () => { picked = i.id; tb.querySelectorAll('tr.is-sel').forEach((x) => x.classList.remove('is-sel')); tr.classList.add('is-sel'); drawChart(); });
      tb.append(tr);
    });
    tbl.append(tb); box.replaceChildren(tbl);
    if (!picked || !all.some((i) => i.id === picked && i.group === els.g.value)) {
      const hm = dash.data('history_items'); const revItem = tw.ready(hm) ? (hm.data.find((m) => (m.leaf || []).includes('revenue.total')) || {}).item : null;
      const pick = list.find((i) => i.key === 'revenue.total') || (revItem && list.find((i) => i.key === 'h:' + revItem)) || list.find((i) => /^(total )?(net )?(revenues?|net sales)$/i.test(i.label)) || list[0];
      picked = pick ? pick.id : null;
    }
    drawChart();
  }
  function drawChart() {
    const gl = dash.data('growth_lines'); const box = document.getElementById('gr-chart');
    if (gl.status === 'error') return tw.fail(box);
    if (!tw.ready(gl) || window.twActive !== 'growthrates') return;
    const it = items(gl.data).find((i) => i.id === picked);
    const title = document.getElementById('gr-detail-title'); const lg = document.getElementById('gr-legend');
    box.replaceChildren();
    if (!it) { title.textContent = '—'; lg.replaceChildren(); return; }
    title.textContent = it.label + ': growth over time';
    const span = els.s.value === 'all' ? Infinity : +els.s.value + 4;
    const data = it.rows.slice(-span).map((r) => ({ ...r, d: new Date(r.quarter) }));
    const ser = [['yoy', 'YoY', dash.colors[0], null], ['stack2', '2-yr stack', dash.colors[1], null], ['stack3', '3-yr stack', dash.colors[2], null], ['qoq', 'QoQ', dash.colors[3], '4 3']];
    lg.replaceChildren(...ser.map(([, n, c, dsh]) => { const s = document.createElement('span'); const w = document.createElement('i'); w.className = 'twg-sw'; w.style.background = c; if (dsh) w.style.opacity = '.7'; s.append(w, n); return s; }));
    const vals = data.flatMap((r) => [r.yoy, r.stack2, r.stack3, r.qoq, r.yoy_lo, r.yoy_hi]).filter((v) => v != null && isFinite(v));
    if (!vals.length) { const p = document.createElement('p'); p.className = 'tw-empty'; p.textContent = 'Not enough history for growth rates.'; box.append(p); return; }
    const W = Math.max(280, box.clientWidth), H = 280;
    const y = d3.scaleLinear([Math.min(0, d3.min(vals)), Math.max(0, d3.max(vals))], [H - 24, 10]).nice(5);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const mL = 52, x = d3.scaleUtc(d3.extent(data, (r) => r.d), [mL, W - 14]);
    const g = svg.append('g');
    g.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 14).attr('y1', y).attr('y2', y).attr('stroke', (v) => (v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
    g.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => d3.format('.0%')(v));
    const every = Math.max(1, Math.ceil(data.length / Math.max(2, Math.floor((W - mL) / 64))));
    const xt = data.filter((r, i) => (data.length - 1 - i) % every === 0);
    g.append('g').selectAll('text').data(xt).join('text').attr('x', (r) => x(r.d)).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((r) => tw.qlabel(r.quarter));
    const f0 = data.find((r) => r.basis === 'nowcast' || r.basis === 'forecast');
    if (f0) g.append('rect').attr('x', x(f0.d) - 8).attr('y', 10).attr('width', W - 14 - x(f0.d) + 8).attr('height', H - 34).attr('fill', 'var(--cds-chart-grid)').attr('opacity', .6);
    g.append('g').selectAll('line').data(data.filter((r) => r.yoy_lo != null && r.yoy_hi != null)).join('line').attr('x1', (r) => x(r.d)).attr('x2', (r) => x(r.d)).attr('y1', (r) => y(r.yoy_lo)).attr('y2', (r) => y(r.yoy_hi)).attr('stroke', dash.colors[0]).attr('stroke-width', 3).attr('stroke-linecap', 'round').attr('opacity', .45);
    ser.forEach(([k, , c, dsh]) => {
      const line = d3.line().defined((r) => r[k] != null && isFinite(r[k])).x((r) => x(r.d)).y((r) => y(r[k]));
      g.append('path').datum(data).attr('fill', 'none').attr('stroke', c).attr('stroke-width', k === 'yoy' ? 2.4 : 1.6).attr('stroke-dasharray', dsh).attr('d', line);
      g.append('g').selectAll('circle').data(data.filter((r) => r[k] != null && isFinite(r[k]))).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(r[k])).attr('r', k === 'yoy' ? 2.6 : 1.8).attr('fill', c);
    });
    const t = tw.tip(box); const hov = g.append('line').attr('y1', 10).attr('y2', H - 24).attr('stroke', 'var(--cds-chart-axis)').attr('opacity', 0);
    svg.append('rect').attr('x', mL).attr('y', 0).attr('width', W - mL).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const [mx] = d3.pointer(ev); const r = data[d3.bisectCenter(data.map((z) => +z.d), +x.invert(mx))];
        hov.attr('x1', x(r.d)).attr('x2', x(r.d)).attr('opacity', 1);
        t.replaceChildren();
        const k = document.createElement('div'); k.className = 'k'; k.textContent = tw.qlabel(r.quarter) + ' · ' + (r.basis === 'reported' ? 'reported' : r.basis === 'twin' ? 'twin estimate' : r.basis) + ' ' + tw.f(it.unit, r.value); t.append(k);
        [['YoY', r.yoy], ['QoQ', r.qoq], ['2-yr stack', r.stack2], ['3-yr stack', r.stack3]].forEach(([n, v]) => { const a = document.createElement('div'); a.textContent = n + ' ' + pc(v); t.append(a); });
        if (r.yoy_lo != null && r.yoy_hi != null) { const a = document.createElement('div'); a.textContent = 'YoY 80% range ' + pc(r.yoy_lo) + ' to ' + pc(r.yoy_hi); t.append(a); }
        const rect = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rect.left, ev.clientY - rect.top);
      })
      .on('mouseleave', () => { t.hidden = true; hov.attr('opacity', 0); });
  }
  [els.m, els.g, els.s].forEach((e) => e.addEventListener('change', drawGrid));
  els.q.addEventListener('input', drawGrid);
  dash.onData(() => { drawNow(); drawGrid(); });
  window.addEventListener('tw-show', () => { drawGrid(); });
})();
