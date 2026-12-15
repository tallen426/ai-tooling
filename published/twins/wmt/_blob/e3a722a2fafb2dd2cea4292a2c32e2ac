
(() => {
  const M = { twin: 'Twin', naive: 'Last quarter', seasonal: 'Last yoy carried', guide_mid: 'Guide midpoint', guide_cal: 'Guide x recent beat' };
  const sel = document.getElementById('bt-metric'); sel.addEventListener('change', () => draw());
  const tdn = (tr, t, c) => { const td = document.createElement('td'); td.textContent = t; if (c) td.className = c; tr.append(td); };
  const pct = (v, d = 1) => (v == null ? '—' : (v >= 0 ? '+' : '') + v.toFixed(d) + '%');
  function draw() {
    const bt = dash.data('backtest'), sc = dash.data('score'), nt = dash.data('notes'); const box = document.getElementById('bt-chart');
    if (bt.status === 'error' || sc.status === 'error') return tw.fail(box);
    if (!tw.ready(bt) || !tw.ready(sc) || window.twActive !== 'backtest') return;
    const lab = {}, uni = {};
    bt.data.forEach((r) => { lab[r.leaf] = r.label || r.leaf; uni[r.leaf] = r.unit || 'usd_mm'; });
    if (!sel.options.length) {
      const leaves = [...new Set(bt.data.map((r) => r.leaf))];
      const first = leaves.includes('revenue.total') ? ['revenue.total'] : [];
      first.concat(leaves.filter((l) => !first.includes(l))).forEach((k) => sel.add(new Option(lab[k], k)));
    }
    const k = sel.value, u = uni[k];
    const rows = bt.data.filter((r) => r.leaf === k && r.actual != null).sort((a, b) => a.quarter < b.quarter ? -1 : 1);
    box.replaceChildren();
    if (!rows.length) { const p = document.createElement('p'); p.className = 'tw-empty'; p.textContent = 'No scored releases for this driver.'; box.append(p); return; }
    const W = Math.max(320, box.clientWidth), H = 280, m = {l: 52, r: 12, t: 12, b: 26};
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const xs = d3.scalePoint(rows.map((r) => r.quarter), [m.l, W - m.r]).padding(0.4);
    const lo = d3.min(rows, (r) => Math.min(r.p10, r.actual)), hi = d3.max(rows, (r) => Math.max(r.p90, r.actual));
    const y = d3.scaleLinear([lo - (hi - lo) * 0.05, hi + (hi - lo) * 0.05], [H - m.b, m.t]).nice();
    svg.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', m.l - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => tw.f(u, v));
    svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y).attr('y2', y).attr('stroke', 'var(--color-border-line)');
    svg.append('g').selectAll('text').data(rows).join('text').attr('x', (r) => xs(r.quarter)).attr('y', H - 8).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((r) => tw.qlabel(r.quarter));
    svg.append('path').datum(rows).attr('fill', dash.colors[0]).attr('fill-opacity', .18).attr('d', d3.area().x((r) => xs(r.quarter)).y0((r) => y(r.p10)).y1((r) => y(r.p90)));
    svg.append('path').datum(rows).attr('fill', 'none').attr('stroke', dash.colors[0]).attr('stroke-width', 2).attr('d', d3.line().x((r) => xs(r.quarter)).y((r) => y(r.p50)));
    const gc = rows.filter((r) => r.guide_cal != null);
    if (gc.length) svg.append('g').selectAll('path').data(gc).join('path').attr('transform', (r) => `translate(${xs(r.quarter)},${y(r.guide_cal)})`).attr('d', d3.symbol(d3.symbolDiamond, 50)()).attr('fill', 'none').attr('stroke', 'var(--color-fg-muted)').attr('stroke-width', 1.5);
    svg.append('g').selectAll('circle').data(rows).join('circle').attr('cx', (r) => xs(r.quarter)).attr('cy', (r) => y(r.actual)).attr('r', 4).attr('fill', 'var(--color-fg)');
    const tb = document.querySelector('#bt-rows tbody'); tb.replaceChildren();
    rows.slice().reverse().forEach((r) => { const tr = document.createElement('tr'); const e = (r.p50 / r.actual - 1) * 100;
      tdn(tr, tw.qlabel(r.quarter)); tdn(tr, tw.f(u, r.actual), 'num'); tdn(tr, tw.f(u, r.p50), 'num'); tdn(tr, pct(e), 'num'); tdn(tr, r.actual >= r.p10 && r.actual <= r.p90 ? 'yes' : 'no'); tb.append(tr); });
    const sb = document.querySelector('#bt-score tbody'); sb.replaceChildren();
    const order = Object.keys(M);
    sc.data.filter((r) => r.leaf === k).sort((a, b) => order.indexOf(a.model) - order.indexOf(b.model)).forEach((r) => { const tr = document.createElement('tr');
      tdn(tr, lab[r.leaf] || r.leaf); tdn(tr, M[r.model] || r.model); tdn(tr, String(r.n), 'num'); tdn(tr, r.mape == null ? '—' : r.mape.toFixed(1) + '%', 'num'); tdn(tr, pct(r.bias), 'num'); tdn(tr, r.coverage80 == null ? '—' : Math.round(r.coverage80 * 100) + '%', 'num'); sb.append(tr); });
    // The summary sentence is computed from the score rows shown, so it cannot drift from the table.
    const tw1 = sc.data.find((r) => r.leaf === k && r.model === 'twin');
    const bench = sc.data.filter((r) => r.leaf === k && r.model !== 'twin' && r.mape != null).sort((a, b) => a.mape - b.mape)[0];
    let s = tw1 ? `${lab[k]}: the twin is off by ${tw1.mape.toFixed(1)}% on average one quarter ahead over ${tw1.n} releases` + (tw1.coverage80 != null ? `, with ${Math.round(tw1.coverage80 * 100)}% of actuals inside its 80% range` : '') + '.' : '';
    if (tw1 && bench) s += ` The best simple benchmark (${M[bench.model] || bench.model}) is off by ${bench.mape.toFixed(1)}%.`;
    const cav = nt.status === 'ok' ? nt.data.find((r) => r.kind === 'bt_caveat') : null;
    document.getElementById('bt-note').textContent = s + (cav ? ' ' + cav.text : '');
  }
  dash.onData(draw); window.addEventListener('tw-show', draw);
})();
