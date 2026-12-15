
(() => {
  function draw() {
    const mv = dash.data('moved'); const box = document.getElementById('moved-chart');
    if (mv.status === 'error') return tw.fail(box);
    if (!tw.ready(mv) || window.twActive !== 'moved') return;
    box.replaceChildren();
    const rows = mv.data.filter((r) => r.shift_sd != null && isFinite(r.shift_sd)).sort((a, b) => Math.abs(b.shift_sd) - Math.abs(a.shift_sd)).slice(0, 16);
    /*twx-moved*/if (!rows.length) { const p = document.createElement('p'); p.className = 'tw-empty'; p.textContent = 'Nothing to compare yet: no earlier run covers the same quarters.'; box.append(p); return; }
    const W = Math.max(320, box.clientWidth), RH = 26, H = rows.length * RH + 30;
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const probe = svg.append('text').attr('font-size', 12);
    const lw = d3.max(rows, (r) => { probe.text(r.label); return probe.node().getComputedTextLength(); }) + 12;
    const vw = d3.max(rows, (r) => { probe.text(tw.f(r.unit, r.before) + ' → ' + tw.f(r.unit, r.after)); return probe.node().getComputedTextLength(); }) + 12; probe.remove();
    const m = d3.max(rows, (r) => Math.abs(r.shift_sd)) || 1;
    const x = d3.scaleLinear([-m, m], [lw, Math.max(lw + 120, W - vw)]).nice();
    const y = (i) => 20 + i * RH;
    svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 10).attr('y2', H - 4).attr('stroke', 'var(--cds-chart-reference)');
    svg.append('g').selectAll('text').data(x.ticks(4)).join('text').attr('x', x).attr('y', 10).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => d3.format('+.1~f')(v) + ' sd');
    const row = svg.append('g').selectAll('g').data(rows).join('g').attr('transform', (r, i) => `translate(0,${y(i)})`);
    row.append('text').attr('x', lw - 8).attr('y', RH / 2).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 12).attr('fill', 'var(--color-fg)').text((r) => r.label);
    row.append('rect').attr('x', (r) => Math.min(x(0), x(r.shift_sd))).attr('y', 6).attr('height', Math.max(6, (RH - 12))).attr('rx', 4)
      .attr('width', (r) => Math.abs(x(r.shift_sd) - x(0))).attr('fill', (r) => r.shift_sd >= 0 ? dash.colors[0] : dash.colors[1]).attr('fill-opacity', (r) => r.sd_ratio < 0.9 ? 1 : .55);
    row.append('text').attr('x', W - 4).attr('y', RH / 2).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').attr('font-variant-numeric', 'tabular-nums').text((r) => tw.f(r.unit, r.before) + ' → ' + tw.f(r.unit, r.after));
  }
  dash.onData(draw); window.addEventListener('tw-show', draw);
})();
