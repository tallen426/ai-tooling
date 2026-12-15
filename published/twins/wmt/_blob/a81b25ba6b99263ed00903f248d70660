
(() => {
  const FYE = window.TWX_FYE || 12;
  if (window.tw && FYE !== 12) {  // fiscal quarter names for a non-December year-end (period-end date in)
    tw.qlabel = (d) => { const x = new Date(d); const m = x.getUTCMonth() + 1; const q = Math.floor(((m - FYE - 1 + 12) % 12) / 3) + 1; const y = m > FYE ? x.getUTCFullYear() + 1 : x.getUTCFullYear(); return 'Q' + q + ' FY' + String(y).slice(2); };
  }
  window.twxFull = true;
  let key = null, map = null;
  window.twxHist = (leaf) => {
    const hs = dash.data('history'), it = dash.data('history_items');
    if (!hs || !it || hs.status !== 'ok' || it.status !== 'ok') return [];
    if (key !== hs.data) {
      key = hs.data; map = new Map(); const byItem = new Map();
      hs.data.forEach((r) => { if (r.freq !== 'FY' && r.end && r.value != null) { if (!byItem.has(r.item)) byItem.set(r.item, []); byItem.get(r.item).push(r); } });
      it.data.forEach((m) => ((v) => { if (Array.isArray(v)) return v; if (typeof v !== 'string' || !v.trim()) return []; const s = v.trim(); if (s.charAt(0) === '[') { try { const a = JSON.parse(s); return Array.isArray(a) ? a : [a]; } catch (e) { /* fall through */ } } return s.split(/[;|,]/).map((x) => x.trim().replace(/^["']|["']$/g, '')).filter(Boolean); })(m.leaf).forEach((l) => { if (!map.has(l) && byItem.has(m.item)) map.set(l, { item: m, rows: byItem.get(m.item).slice().sort((a, b) => (a.end < b.end ? -1 : 1)) }); }));
    }
    const h = map.get(leaf); return h ? h.rows : [];
  };
  const f = (u, v) => tw.f(u, v);
  tw.fan = (box, rows, unit, opts = {}) => {
    box.replaceChildren();
    const leaf = rows.length ? rows[0].leaf : null;
    let data = rows.map((r) => ({ ...r, d: new Date(r.quarter) }));
    const hx = window.twxFull && leaf ? window.twxHist(leaf) : [];
    const first = data.length ? Math.min(...data.map((r) => +r.d)) : Infinity;
    const pre = hx.filter((h) => +new Date(h.end) < first - 20 * 864e5).map((h) => ({ quarter: h.end, d: new Date(h.end), p10: null, p50: null, p90: null, reported: h.value, hist: true, source: h.source }));
    data = pre.concat(data).sort((a, b) => a.d - b.d);
    const note = document.getElementById('twx-note'); if (note && box.id === 'history-chart') note.hidden = !pre.length;
    if (!data.length) { const p = document.createElement('p'); p.className = 'tw-empty'; p.textContent = 'No estimate for this driver.'; box.append(p); return; }
    const W = Math.max(280, box.clientWidth), H = opts.height || 260;
    const ys = data.flatMap((r) => [r.p10, r.p90, r.reported].filter((v) => v != null && isFinite(v)));
    const y = d3.scaleLinear([d3.min(ys), d3.max(ys)], [H - 24, 8]).nice(5);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const probe = svg.append('text').attr('font-size', 11).text(f(unit, y.domain()[1]));
    const mL = Math.ceil(probe.node().getComputedTextLength()) + 10; probe.remove();
    const x = d3.scaleUtc(d3.extent(data, (r) => r.d), [mL, W - 12]);
    const g = svg.append('g');
    g.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 12).attr('y1', y).attr('y2', y).attr('stroke', 'var(--cds-chart-grid)');
    g.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => f(unit, v));
    const xt = x.ticks(Math.max(2, Math.floor((W - mL) / 70)));
    g.append('g').selectAll('text').data(xt).join('text').attr('x', x).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((d) => d3.utcFormat('%Y')(d));
    const nowStart = data.find((r) => r.nowcast);
    if (nowStart) g.append('rect').attr('x', x(nowStart.d) - 8).attr('y', 8).attr('width', Math.max(0, W - 12 - x(nowStart.d) + 8)).attr('height', H - 32).attr('fill', 'var(--cds-chart-grid)').attr('opacity', .6);
    const tw0 = data.find((r) => !r.hist);
    if (pre.length && tw0) {
      g.append('line').attr('x1', x(tw0.d)).attr('x2', x(tw0.d)).attr('y1', 8).attr('y2', H - 24).attr('stroke', 'var(--cds-chart-axis)').attr('stroke-dasharray', '3 3');
      g.append('text').attr('x', x(tw0.d) + 4).attr('y', 16).attr('font-size', 10).attr('fill', 'var(--color-fg-muted)').text('twin from ' + tw.qlabel(tw0.quarter));
    }
    const est = data.filter((r) => !r.hist);
    g.append('path').datum(est).attr('fill', dash.colors[0]).attr('fill-opacity', .18).attr('d', d3.area().defined((r) => r.p10 != null && r.p90 != null).x((r) => x(r.d)).y0((r) => y(r.p10)).y1((r) => y(r.p90)));
    g.append('path').datum(est).attr('fill', 'none').attr('stroke', dash.colors[0]).attr('stroke-width', 2).attr('stroke-linecap', 'round').attr('stroke-linejoin', 'round').attr('d', d3.line().defined((r) => r.p50 != null).x((r) => x(r.d)).y((r) => y(r.p50)));
    if (pre.length) {
      const join = pre.concat(est.filter((r) => r.reported != null).slice(0, 1));
      g.append('path').datum(join).attr('fill', 'none').attr('stroke', 'var(--color-fg-muted)').attr('stroke-width', 1.4).attr('d', d3.line().x((r) => x(r.d)).y((r) => y(r.reported)));
      g.append('g').selectAll('circle').data(pre).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(r.reported)).attr('r', 2.6).attr('fill', 'var(--color-panel)').attr('stroke', 'var(--color-fg)').attr('stroke-width', 1.2);
    }
    g.append('g').selectAll('circle').data(est.filter((r) => r.reported != null)).join('circle').attr('cx', (r) => x(r.d)).attr('cy', (r) => y(r.reported)).attr('r', 3).attr('fill', 'var(--color-fg)');
    const last = est[est.length - 1];
    if (last && last.p50 != null) g.append('circle').attr('cx', x(last.d)).attr('cy', y(last.p50)).attr('r', 4.5).attr('fill', dash.colors[0]).attr('stroke', 'var(--color-panel)').attr('stroke-width', 2);
    const t = tw.tip(box); const hov = g.append('line').attr('y1', 8).attr('y2', H - 24).attr('stroke', 'var(--cds-chart-axis)').attr('opacity', 0);
    svg.append('rect').attr('x', mL).attr('y', 0).attr('width', W - mL).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const [mx] = d3.pointer(ev); const i = d3.bisectCenter(data.map((r) => +r.d), +x.invert(mx)); const r = data[i];
        hov.attr('x1', x(r.d)).attr('x2', x(r.d)).attr('opacity', 1);
        t.replaceChildren();
        const k = document.createElement('div'); k.className = 'k'; k.textContent = tw.qlabel(r.quarter) + (r.nowcast ? ' · nowcast' : r.hist ? ' · reported' : ''); t.append(k);
        if (r.hist) { const a = document.createElement('div'); a.textContent = f(unit, r.reported) + '  (' + (r.source || 'filing') + ')'; t.append(a); }
        else {
          const a = document.createElement('div'); a.textContent = 'Twin ' + f(unit, r.p50) + '  (' + f(unit, r.p10) + ' – ' + f(unit, r.p90) + ')'; t.append(a);
          if (r.reported != null) { const b = document.createElement('div'); b.textContent = 'Reported ' + f(unit, r.reported); t.append(b); }
        }
        const rect = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rect.left, ev.clientY - rect.top);
      })
      .on('mouseleave', () => { t.hidden = true; hov.attr('opacity', 0); });
  };
  document.querySelectorAll('[data-twx-range]').forEach((b) => b.addEventListener('click', () => {
    window.twxFull = b.dataset.twxRange === 'full';
    document.querySelectorAll('[data-twx-range]').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    window.dispatchEvent(new Event('tw-show'));
  }));
  let hsSeen = null;  // redraw once when the history arrives so the charts extend
  dash.onData(() => { const hs = dash.data('history'), it = dash.data('history_items'); if (hs && it && hs.status === 'ok' && it.status === 'ok' && hsSeen !== hs.data) { hsSeen = hs.data; window.dispatchEvent(new Event('tw-show')); } });
})();
