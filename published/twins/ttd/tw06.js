
(() => {
  let picked = 'revenue.total';
  const legend = document.getElementById('tree-legend');
  legend.replaceChildren(...Object.keys(tw.pinName).map((k) => { const s = document.createElement('span'); const w = document.createElement('i'); w.className = 'tw-sw'; w.style.background = tw.pinColor[k]; s.append(w, tw.pinName[k]); return s; }));
  function detail() {
    const tr = dash.data('tree'), sr = dash.data('series'), ev = dash.data('evidence');
    if (!tw.ready(tr)) return;
    const n = tr.data.find((r) => r.leaf === picked) || tr.data[0];
    document.getElementById('detail-title').textContent = n.label;
    document.getElementById('detail-desc').textContent = n.description || n.leaf;
    const dl = document.getElementById('detail-stats'); dl.replaceChildren();
    const add = (k, v, fld) => { const a = document.createElement('dt'); a.textContent = k; const b = document.createElement('dd'); b.textContent = v; if (fld) { b.dataset.source = 'tree'; b.dataset.field = fld; b.dataset.where = 'leaf=' + encodeURIComponent(n.leaf); } dl.append(a, b); };
    add('Last reported quarter', tw.f(n.unit, n.p50_last), 'p50_last');
    add('80% range', tw.f(n.unit, n.p10_last) + ' – ' + tw.f(n.unit, n.p90_last));
    add('Source of the estimate', tw.pinName[n.pin]);
    if (n.post_prior_sd != null) add('Uncertainty left vs prior', d3.format('.0%')(n.post_prior_sd), 'post_prior_sd');
    const box = document.getElementById('detail-chart');
    if (tw.ready(sr)) tw.fan(box, sr.data.filter((r) => r.leaf === n.leaf), n.unit, { height: 180 });
    const ul = document.getElementById('detail-ev'); ul.replaceChildren();
    if (tw.ready(ev)) {
      const mine = ev.data.filter((r) => r.leaf === n.leaf).sort((a, b) => b.quarter.localeCompare(a.quarter));
      if (!mine.length) { const li = document.createElement('li'); li.className = 'tw-empty'; li.textContent = 'No outside readings for this driver; it is set by reported figures and the structure.'; ul.append(li); }
      mine.forEach((r) => {
        const li = document.createElement('li');
        const h = document.createElement('div'); h.textContent = r.period + ' · reading ' + tw.f(r.unit, r.evidence) + ' · model ' + tw.f(r.unit, r.model_p50);
        h.className = Math.abs(r.z) > 1 ? 'warn' : ''; h.dataset.source = 'evidence'; h.dataset.field = 'model_p50'; h.dataset.where = 'id=' + encodeURIComponent(r.id);
        const p = document.createElement('div'); p.className = 'tw-note'; p.textContent = r.notes;
        li.append(h, p); ul.append(li);
      });
    }
  }
  function draw() {
    const tr = dash.data('tree'), ed = dash.data('edges'); const box = document.getElementById('tree-chart');
    if (tr.status === 'error' || ed.status === 'error') return tw.fail(box);
    if (!tw.ready(tr) || !tw.ready(ed) || window.twActive !== 'tree') return;
    box.replaceChildren();
    const nodes = tr.data.map((d) => ({ ...d })); const byId = Object.fromEntries(nodes.map((d) => [d.leaf, d]));
    const links = ed.data.filter((e) => byId[e.parent] && byId[e.child]);
    const cols = d3.group(nodes, (d) => d.rank); const maxR = d3.max(nodes, (d) => d.rank);
    const NW = 170, NH = 40, CG = 48, RG = 8;
    const tallest = d3.max([...cols.values()], (c) => c.length);
    const W = (maxR + 1) * NW + maxR * CG + 16, H = tallest * (NH + RG) + 16;
    for (let r = 0; r <= maxR; r++) {
      const col = cols.get(r) || [];
      col.forEach((d) => { const ps = links.filter((e) => e.child === d.leaf && byId[e.parent].y != null).map((e) => byId[e.parent].y); d._k = ps.length ? d3.mean(ps) : 0; });
      col.sort((a, b) => a._k - b._k || a.label.localeCompare(b.label));
      const off = (tallest - col.length) * (NH + RG) / 2;
      col.forEach((d, i) => { d.x = 8 + r * (NW + CG); d.y = 8 + off + i * (NH + RG); });
    }
    box.style.width = W + 'px'; box.style.minHeight = H + 'px';
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('viewBox', `0 0 ${W} ${H}`);
    const link = svg.append('g').attr('fill', 'none').selectAll('path').data(links).join('path')
      .attr('d', (e) => { const a = byId[e.parent], b = byId[e.child]; const x1 = a.x + NW, y1 = a.y + NH / 2, x2 = b.x, y2 = b.y + NH / 2; return `M${x1},${y1}C${(x1 + x2) / 2},${y1} ${(x1 + x2) / 2},${y2} ${x2},${y2}`; })
      .attr('stroke', 'var(--cds-chart-axis)').attr('stroke-opacity', .35).attr('stroke-dasharray', (e) => e.kind === 'estimated' ? '4 3' : null);
    const g = svg.append('g').selectAll('g').data(nodes).join('g').attr('class', (d) => 'tw-node' + (d.leaf === picked ? ' is-sel' : ''))
      .attr('transform', (d) => `translate(${d.x},${d.y})`).attr('tabindex', 0).attr('role', 'button').attr('aria-label', (d) => d.label);
    g.append('rect').attr('width', NW).attr('height', NH).attr('rx', 6).attr('fill', 'var(--color-bg)').attr('stroke', (d) => tw.pinColor[d.pin]);
    g.append('rect').attr('width', 5).attr('height', NH).attr('rx', 2).attr('fill', (d) => tw.pinColor[d.pin]);
    g.append('text').attr('x', 12).attr('y', 16).attr('font-size', 11.5).attr('fill', 'var(--color-fg)').text((d) => d.label.length > 26 ? d.label.slice(0, 25) + '…' : d.label);
    g.append('text').attr('x', 12).attr('y', 31).attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').attr('font-variant-numeric', 'tabular-nums').text((d) => tw.f(d.unit, d.p50_last) + (d.evidence ? '  ·  ' + d.evidence + ' reading' + (d.evidence > 1 ? 's' : '') : ''));
    const hi = (leaf) => link.attr('stroke-opacity', (e) => e.parent === leaf || e.child === leaf ? .9 : .2).attr('stroke', (e) => e.parent === leaf || e.child === leaf ? 'var(--color-fg)' : 'var(--cds-chart-axis)');
    const pick = (d) => { picked = d.leaf; g.attr('class', (x) => 'tw-node' + (x.leaf === picked ? ' is-sel' : '')); hi(picked); detail(); };
    g.on('click', (ev, d) => pick(d)).on('keydown', (ev, d) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); pick(d); } })
      .on('mouseenter', (ev, d) => hi(d.leaf)).on('mouseleave', () => hi(picked));
    hi(picked); detail();
  }
  dash.onData(draw); window.addEventListener('tw-show', draw);
})();
