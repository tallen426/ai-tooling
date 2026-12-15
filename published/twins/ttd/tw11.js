
(() => {
  const td = (tr, t, c) => { const x = document.createElement('td'); x.textContent = t; if (c) x.className = c; tr.append(x); return x; };
  const pc = d3.format('+.1%');
  const sel = ['sens-test', 'sens-metric', 'sens-fy'].map((i) => document.getElementById(i));
  sel.forEach((e) => e.addEventListener('change', () => draw()));
  const TEST = { pct10: 'Same size: +10%', sd: 'One plausible move' };
  function draw() {
    const sd = dash.data('sensitivity'); const box = document.getElementById('sens-chart');
    if (sd.status === 'error') return tw.fail(box);
    if (!tw.ready(sd) || window.twActive !== 'sens') return;
    if (!sel[0].options.length) {
      [...new Set(sd.data.map((r) => r.test))].forEach((v) => sel[0].add(new Option(TEST[v] || v, v)));
      const ml = {}; sd.data.forEach((r) => { ml[r.metric] = r.metric_label || r.metric; });
      Object.keys(ml).forEach((v) => sel[1].add(new Option(ml[v], v)));
      [...new Set(sd.data.map((r) => r.fy))].sort((a, b) => b - a).forEach((v) => sel[2].add(new Option('FY' + String(v).slice(2), String(v))));
    }
    const [test, met, fy] = sel.map((e) => e.value);
    const rows = sd.data.filter((r) => r.test === test && r.metric === met && String(r.fy) === fy);
    const mlab = (rows[0] && rows[0].metric_label) || met;
    const top = rows.filter((r) => Math.abs(r.effect) > 5e-5).sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect)).slice(0, 14);
    document.getElementById('sens-title').textContent = 'What moves FY' + fy.slice(2) + ' ' + mlab.toLowerCase();
    document.getElementById('sens-zero').textContent = 'No effect on this output: ' + (rows.filter((r) => Math.abs(r.effect) <= 5e-5).map((r) => r.label).join(', ') || 'none') + '.';
    box.replaceChildren();
    const W = Math.max(320, box.clientWidth), rh = 26, H = top.length * rh + 30, m = {l: 190, r: 56, t: 6, b: 22};
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const ext = d3.max(top, (r) => Math.abs(r.effect)) || 0.01;
    const x = d3.scaleLinear([-ext, ext], [m.l, W - m.r]).nice(); const y = d3.scaleBand(top.map((r) => r.node), [m.t, H - m.b]).padding(0.25);
    svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', m.t).attr('y2', H - m.b).attr('stroke', 'var(--color-border-line)');
    svg.append('g').selectAll('text').data(x.ticks(5)).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => d3.format('+.0%')(v));
    svg.append('g').selectAll('text').data(top).join('text').attr('x', m.l - 8).attr('y', (r) => y(r.node) + y.bandwidth() / 2).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11.5).attr('fill', 'var(--color-fg)').text((r) => r.label.length > 30 ? r.label.slice(0, 29) + '…' : r.label);
    svg.append('g').selectAll('rect').data(top).join('rect').attr('x', (r) => Math.min(x(0), x(r.effect))).attr('width', (r) => Math.abs(x(r.effect) - x(0))).attr('y', (r) => y(r.node)).attr('height', y.bandwidth()).attr('rx', 3).attr('fill', (r) => r.effect >= 0 ? dash.colors[0] : dash.colors[1]);
    svg.append('g').selectAll('text').data(top).join('text').attr('x', (r) => r.effect >= 0 ? x(r.effect) + 5 : x(r.effect) - 5).attr('y', (r) => y(r.node) + y.bandwidth() / 2).attr('dy', '0.32em').attr('text-anchor', (r) => r.effect >= 0 ? 'start' : 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((r) => pc(r.effect));
  }
  dash.onData(draw); window.addEventListener('tw-show', draw);
})();
