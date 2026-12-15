
(() => {
  const sel = document.getElementById('sc-metric'); sel.addEventListener('change', () => draw());
  const short = (n) => n.replace(/ \(.*$/, '');
  const td = (tr, t, c) => { const x = document.createElement('td'); x.textContent = t; if (c) x.className = c; tr.append(x); return x; };
  function draw() {
    const sc = dash.data('scenarios'); const box = document.getElementById('sc-chart');
    if (sc.status === 'error') return tw.fail(box);
    if (!tw.ready(sc) || window.twActive !== 'scenarios') return;
    const lab = {}, uni = {};
    sc.data.forEach((r) => { lab[r.metric] = r.label || r.metric; uni[r.metric] = r.unit || 'usd_mm'; });
    if (!sel.options.length) Object.keys(lab).forEach((k) => sel.add(new Option(lab[k], k)));
    const k = sel.value, u = uni[k];
    const rows = sc.data.filter((r) => r.metric === k);
    const names = [...new Set(rows.map((r) => r.scenario))];
    const isBase = (n) => /^baseline/.test(n), nof = (n) => /no_fade|undamped/.test(n);
    const base = rows.filter((r) => r.scenario === (names.find(isBase) || names[0])).sort((a, b) => a.fy - b.fy);
    box.replaceChildren();
    const W = Math.max(320, box.clientWidth), H = 420, m = {l: 64, r: 150, t: 12, b: 26};
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const shown = rows.filter((r) => !nof(r.scenario));
    const x = d3.scaleLinear(d3.extent(rows, (r) => r.fy), [m.l, W - m.r]);
    const hi = d3.max(shown, (r) => r.p90), lo = Math.min(0, d3.min(shown, (r) => r.p10));
    const y = d3.scaleLinear([lo, hi * 1.03], [H - m.b, m.t]).nice();
    svg.append('g').selectAll('line').data(y.ticks(6)).join('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y).attr('y2', y).attr('stroke', 'var(--color-border-line)');
    svg.append('g').selectAll('text').data(y.ticks(6)).join('text').attr('x', m.l - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => tw.f(u, v));
    svg.append('g').selectAll('text').data(x.ticks(8).filter(Number.isInteger)).join('text').attr('x', x).attr('y', H - 8).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => 'FY' + String(v).slice(2));
    svg.append('path').datum(base).attr('fill', dash.colors[0]).attr('fill-opacity', .15).attr('d', d3.area().x((r) => x(r.fy)).y0((r) => y(r.p10)).y1((r) => y(r.p90)));
    names.forEach((n, i) => {
      const pts = rows.filter((r) => r.scenario === n && (!nof(n) || r.p50 <= y.domain()[1])).sort((a, b) => a.fy - b.fy);
      svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', nof(n) ? 'var(--color-fg-muted)' : dash.colors[i % dash.colors.length]).attr('stroke-width', isBase(n) ? 2.8 : 1.6).attr('stroke-dasharray', nof(n) ? '4 3' : null).attr('d', d3.line().x((r) => x(r.fy)).y((r) => y(r.p50)));
      const last = pts[pts.length - 1];
      if (last && !nof(n)) svg.append('text').attr('x', W - m.r + 6).attr('y', y(last.p50)).attr('dy', '0.32em').attr('font-size', 10.5).attr('fill', 'var(--color-fg-muted)').text(short(n).slice(0, 22));
    });
    const t = tw.tip(box); const hov = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).attr('stroke', 'var(--cds-chart-axis)').attr('opacity', 0);
    svg.append('rect').attr('x', m.l).attr('y', 0).attr('width', W - m.l - m.r).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const fy = Math.round(x.invert(d3.pointer(ev)[0])); hov.attr('x1', x(fy)).attr('x2', x(fy)).attr('opacity', 1);
        t.replaceChildren(); const kk = document.createElement('div'); kk.className = 'k'; kk.textContent = 'FY' + fy; t.append(kk);
        names.forEach((n) => { const r = rows.find((q) => q.scenario === n && q.fy === fy); if (r) { const d = document.createElement('div'); d.textContent = short(n) + ' ' + tw.f(u, r.p50); t.append(d); } });
        const rect = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rect.left, ev.clientY - rect.top);
      }).on('mouseleave', () => { t.hidden = true; hov.attr('opacity', 0); });
    // table columns: years flagged `col` in the data, else up to six evenly spaced years
    const fys = [...new Set(rows.map((r) => r.fy))].sort((a, b) => a - b);
    const flagged = [...new Set(rows.filter((r) => r.col).map((r) => r.fy))].sort((a, b) => a - b);
    const cols = flagged.length ? flagged : fys.filter((_, i) => fys.length <= 6 || i % Math.ceil(fys.length / 6) === 0);
    const head = document.getElementById('sc-head');
    head.replaceChildren(...['Scenario'].concat(cols.map((c) => 'FY' + String(c).slice(2))).map((h, i) => { const th = document.createElement('th'); th.textContent = h; if (i) th.className = 'num'; return th; }));
    const tb = document.querySelector('#sc-table tbody'); tb.replaceChildren();
    names.forEach((n) => { const tr = document.createElement('tr'); td(tr, n);
      cols.forEach((fy) => { const r = rows.find((q) => q.scenario === n && q.fy === fy); td(tr, r ? tw.f(u, r.p50) + ' (' + tw.f(u, r.p10) + ' to ' + tw.f(u, r.p90) + ')' : '—', 'num'); });
      tb.append(tr); });
  }
  dash.onData(draw); window.addEventListener('tw-show', draw);
})();
