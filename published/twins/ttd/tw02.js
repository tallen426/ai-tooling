
(() => {
  const fmt = {
    usd: (v) => '$' + d3.format(',.2f')(v),
    usd_mm: (v) => Math.abs(v) >= 1000 ? '$' + d3.format(',.1f')(v / 1000) + 'bn' : '$' + d3.format(',.0f')(v) + 'mm',
    people_mm: (v) => d3.format(',.0f')(v) + 'mm',
    count_mm: (v) => d3.format(',.1f')(v) + 'mm',
    ratio: (v) => d3.format('.1%')(v),
    pct: (v) => d3.format('.0%')(v),
    usd_per_mille: (v) => '$' + d3.format('.2f')(v),
    index: (v) => d3.format('.2f')(v),
    usd_per_share: (v) => '$' + d3.format('.2f')(v),
    shares_mm: (v) => d3.format(',.0f')(v) + 'mm',
  };
  const f = (unit, v) => {
    if (v == null || !isFinite(v)) return '—';
    if (fmt[unit]) return fmt[unit](v);
    if (/^usd_mm/.test(unit)) return fmt.usd_mm(v);
    return d3.format(',.2~f')(v);
  };
  const qlabel = (d) => { const x = new Date(d); return 'Q' + (Math.floor(x.getUTCMonth() / 3) + 1) + ' ' + String(x.getUTCFullYear()).slice(2); };
  const pinColor = { reported: 'var(--cds-chart-status-critical)', anchored: dash.colors[0], partly: dash.colors[2], assumed: 'var(--cds-chart-muted)' };
  const pinName = { reported: 'Reported directly', anchored: 'Pinned by data', partly: 'Partly informed', assumed: 'Mostly assumption' };
  const fail = (el) => { el.replaceChildren(); const p = document.createElement('div'); p.className = 'tw-fail'; p.textContent = 'Failed to load'; el.append(p); };
  const tip = (box) => { let t = box.querySelector(':scope > .tw-tip'); if (!t) { t = document.createElement('div'); t.className = 'tw-tip'; t.hidden = true; box.append(t); } return t; };
  const place = (box, t, x, y) => { const w = box.clientWidth; t.hidden = false; const tw = t.offsetWidth; t.style.left = Math.max(0, Math.min(w - tw, x + 12)) + 'px'; t.style.top = Math.max(0, y - 10) + 'px'; };
  const fan = (box, rows, unit, opts = {}) => {
    box.replaceChildren();
    if (!rows.length) { const p = document.createElement('p'); p.className = 'tw-empty'; p.textContent = 'No estimate for this driver.'; box.append(p); return; }
    const W = Math.max(280, box.clientWidth), H = opts.height || 260;
    const data = rows.map((r) => ({ ...r, d: new Date(r.quarter) }));
    const ys = data.flatMap((r) => [r.p10, r.p90, r.reported].filter((v) => v != null));
    const y = d3.scaleLinear([d3.min(ys), d3.max(ys)], [H - 24, 8]).nice(5);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const probe = svg.append('text').attr('font-size', 11).text(f(unit, y.domain()[1]));
    const mL = Math.ceil(probe.node().getComputedTextLength()) + 10; probe.remove();
    const x = d3.scaleUtc(d3.extent(data, (r) => r.d), [mL, W - 12]);
    const g = svg.append('g');
    g.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 12).attr('y1', y).attr('y2', y).attr('stroke', 'var(--cds-chart-grid)');
    g.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => f(unit, v));
    const xt = x.ticks(Math.max(2, Math.floor((W - mL) / 90)));
    g.append('g').selectAll('text').data(xt).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((d) => d3.utcFormat('%Y')(d));
    const nowStart = data.find((r) => r.nowcast);
    if (nowStart) g.append('rect').attr('x', x(nowStart.d) - 8).attr('y', 8).attr('width', W - 12 - x(nowStart.d) + 8).attr('height', H - 32).attr('fill', 'var(--cds-chart-grid)').attr('opacity', .6);
    g.append('path').datum(data).attr('fill', dash.colors[0]).attr('fill-opacity', .18).attr('d', d3.area().x((r) => x(r.d)).y0((r) => y(r.p10)).y1((r) => y(r.p90)));
    g.append('path').datum(data).attr('fill', 'none').attr('stroke', dash.colors[0]).attr('stroke-width', 2).attr('stroke-linecap', 'round').attr('stroke-linejoin', 'round').attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.p50)));
    g.append('g').selectAll('circle').data(data.filter((r) => r.reported != null)).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(r.reported)).attr('r', 3).attr('fill', 'var(--color-fg)');
    const last = data[data.length - 1];
    g.append('circle').attr('cx', x(last.d)).attr('cy', y(last.p50)).attr('r', 4.5).attr('fill', dash.colors[0]).attr('stroke', 'var(--color-panel)').attr('stroke-width', 2);
    const t = tip(box); const hov = g.append('line').attr('y1', 8).attr('y2', H - 24).attr('stroke', 'var(--cds-chart-axis)').attr('opacity', 0);
    svg.append('rect').attr('x', mL).attr('y', 0).attr('width', W - mL).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const [mx] = d3.pointer(ev); const i = d3.bisectCenter(data.map((r) => +r.d), +x.invert(mx)); const r = data[i];
        hov.attr('x1', x(r.d)).attr('x2', x(r.d)).attr('opacity', 1);
        t.replaceChildren();
        const k = document.createElement('div'); k.className = 'k'; k.textContent = qlabel(r.quarter) + (r.nowcast ? ' · nowcast' : ''); t.append(k);
        const a = document.createElement('div'); a.textContent = 'Twin ' + f(unit, r.p50) + '  (' + f(unit, r.p10) + ' – ' + f(unit, r.p90) + ')'; t.append(a);
        if (r.reported != null) { const b = document.createElement('div'); b.textContent = 'Reported ' + f(unit, r.reported); t.append(b); }
        const rect = box.getBoundingClientRect(); place(box, t, ev.clientX - rect.left, ev.clientY - rect.top);
      })
      .on('mouseleave', () => { t.hidden = true; hov.attr('opacity', 0); });
  };
  const safeUrl = (u) => /^https:\/\//.test(u || '') ? u : null;
  const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return 'source'; } };
  window.tw = { f, fmt, qlabel, pinColor, pinName, fail, tip, place, fan, safeUrl, host, ready: (s) => s.status === 'ok' };
})();
