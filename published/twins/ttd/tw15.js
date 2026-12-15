
(() => {
  const PAGE = 36;
  const st = { freq: 'Q', meas: 'level', item: null, sec: 'all', q: '', shown: PAGE };
  const el = (id) => document.getElementById(id);
  const fv = (u, v) => (v == null || !isFinite(v) ? '—' : u === 'mult' ? d3.format('.1f')(v) + 'x' : u === 'count' || u === 'number' ? d3.format(',.4~r')(v) : tw.f(u, v));
  const pc = (v) => (v == null || !isFinite(v) ? 'n/m' : d3.format('+.1%')(v));
  let cacheKey = null, idx = null;
  function index(hs, its) {
    if (cacheKey === hs.data) return idx;
    const by = new Map();
    hs.data.forEach((r) => { if (!by.has(r.item)) by.set(r.item, { Q: [], FY: [] }); by.get(r.item)[r.freq === 'FY' ? 'FY' : 'Q'].push(r); });
    by.forEach((v) => { const k = (r) => r.fy * 10 + (r.q || 5); v.Q.sort((a, b) => k(a) - k(b)); v.FY.sort((a, b) => a.fy - b.fy); });
    const meta = new Map(its.data.map((m) => [m.item, m]));
    cacheKey = hs.data; idx = { by, meta, list: its.data.filter((m) => by.has(m.item)) };
    return idx;
  }
  const yoyOf = (pts, freq) => {
    const m = new Map(pts.map((r) => [freq === 'FY' ? r.fy : r.fy * 10 + r.q, r]));
    return pts.map((r) => { const p = m.get(freq === 'FY' ? r.fy - 1 : (r.fy - 1) * 10 + r.q); return { ...r, yoy: p && p.value > 0 && r.value >= 0 ? r.value / p.value - 1 : null }; });
  };
  const ratioUnit = (u) => u === 'ratio';
  function series(it, freq, meas) {
    const v = idx.by.get(it.item); if (!v) return [];
    const pts = freq === 'FY' ? v.FY : v.Q;
    if (meas === 'level' || ratioUnit(it.unit)) return pts.map((r) => ({ ...r, y: r.value }));
    return yoyOf(pts, freq).map((r) => ({ ...r, y: r.yoy }));
  }
  function bars(box, pts, unit, opts) {
    box.replaceChildren();
    const data = pts.filter((r) => r.y != null && isFinite(r.y));
    if (!data.length) { const p = document.createElement('p'); p.className = 'tw-empty'; p.textContent = 'No figures for this view.'; box.append(p); return; }
    const W = Math.max(280, box.clientWidth), H = opts.h, mini = !!opts.mini;
    const lo = Math.min(0, d3.min(data, (r) => r.y)), hi = Math.max(0, d3.max(data, (r) => r.y));
    const y = d3.scaleLinear([lo, hi], [H - (mini ? 2 : 22), mini ? 2 : 8]).nice(mini ? 2 : 5);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`).attr('preserveAspectRatio', mini ? 'none' : null);
    let mL = 0;
    if (!mini) { const pr = svg.append('text').attr('font-size', 11).text(opts.pct ? '-100%' : fv(unit, y.domain()[1])); mL = Math.ceil(pr.node().getComputedTextLength()) + 10; pr.remove(); }
    const x = d3.scaleBand(data.map((r) => r.period), [mL, W - (mini ? 0 : 8)]).padding(data.length > 30 ? 0.15 : 0.25);
    const g = svg.append('g');
    if (!mini) {
      g.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 8).attr('y1', y).attr('y2', y).attr('stroke', (v) => (v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'));
      g.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => (opts.pct ? d3.format('.0%')(v) : fv(unit, v)));
      const every = Math.max(1, Math.ceil(data.length / Math.max(2, Math.floor((W - mL) / 56))));
      g.append('g').selectAll('text').data(data.filter((r, i) => (data.length - 1 - i) % every === 0)).join('text').attr('x', (r) => x(r.period) + x.bandwidth() / 2).attr('y', H - 6).attr('text-anchor', (r, i, n) => (i === n.length - 1 && x(r.period) + x.bandwidth() / 2 > W - 30 ? 'end' : 'middle')).attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((r) => r.period);
    }
    const col = (r) => (r.y < 0 ? dash.colors[1] : dash.colors[0]);
    g.append('g').selectAll('rect').data(data).join('rect').attr('x', (r) => x(r.period)).attr('width', x.bandwidth()).attr('y', (r) => Math.min(y(0), y(r.y))).attr('height', (r) => Math.max(mini ? 0.5 : 1, Math.abs(y(r.y) - y(0)))).attr('rx', mini ? 0 : 1.5).attr('fill', col)
      .attr('fill-opacity', (r) => (/^derived|^implied|^= FY|earlier basis/.test(r.source || '') ? 0.55 : 1));
    if (mini) return;
    const t = tw.tip(box);
    svg.append('rect').attr('x', mL).attr('y', 0).attr('width', W - mL).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const [mx] = d3.pointer(ev); const i = Math.max(0, Math.min(data.length - 1, Math.floor((mx - mL) / x.step()))); const r = data[i];
        t.replaceChildren();
        const k = document.createElement('div'); k.className = 'k'; k.textContent = r.period + ' · ' + (r.source || ''); t.append(k);
        const a = document.createElement('div'); a.textContent = opts.pct ? 'YoY ' + pc(r.y) + ' (' + fv(unit, r.value) + ')' : fv(unit, r.y); t.append(a);
        const rect = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rect.left, ev.clientY - rect.top);
      })
      .on('mouseleave', () => { t.hidden = true; });
  }
  function drawDetail() {
    const hs = dash.data('history'), its = dash.data('history_items'); const box = el('hist-chart');
    if (hs.status === 'error' || its.status === 'error') return tw.fail(box);
    if (!tw.ready(hs) || !tw.ready(its) || window.twActive !== 'history') return;
    index(hs, its);
    if (!st.item || !idx.meta.has(st.item)) {
      const rev = idx.list.find((m) => (m.leaf || []).includes('revenue.total'))
        || idx.list.find((m) => m.section === 'Income statement' && /^(total )?(net )?(revenues?|net sales|sales)$/i.test(m.label))
        || idx.list.find((m) => m.section === 'Income statement' && /revenue|sales/i.test(m.label));
      st.item = (rev || idx.list[0] || {}).item;
    }
    const it = idx.meta.get(st.item); if (!it) return;
    el('hist-title').textContent = it.label;
    const isPct = st.meas === 'yoy' && !ratioUnit(it.unit);
    const span = [it.q_first ? 'quarters ' + it.q_first + ' to ' + it.q_last : 'no quarterly figures', it.fy_first ? 'fiscal years FY' + String(it.fy_first).slice(2) + ' to FY' + String(it.fy_last).slice(2) : 'no fiscal-year figures'].join(' · ');
    el('hist-sub').textContent = it.section + ' · ' + span + (st.meas === 'yoy' && ratioUnit(it.unit) ? ' · YoY is not shown for ratios' : '') + ((it.leaf || []).length ? ' · twin driver' : '');
    bars(box, series(it, st.freq, st.meas), it.unit, { h: 300, pct: isPct });
    // fiscal year x quarter table
    const v = idx.by.get(it.item); const qy = yoyOf(v.Q, 'Q'), fy = yoyOf(v.FY, 'FY');
    const years = [...new Set([...v.Q.map((r) => r.fy), ...v.FY.map((r) => r.fy)])].sort((a, b) => b - a);
    const tbl = document.createElement('table'); tbl.className = 'tw-table twh-tbl';
    const hr = document.createElement('tr');
    ['Fiscal year', 'Q1', 'Q2', 'Q3', 'Q4', 'FY'].forEach((h, i) => { const th = document.createElement('th'); th.textContent = h; th.className = i ? 'num' + (i === 5 ? ' fy' : '') : ''; hr.append(th); });
    const th = document.createElement('thead'); th.append(hr); tbl.append(th);
    const tb = document.createElement('tbody');
    const cell = (r, isFy) => {
      const td = document.createElement('td'); td.className = 'num' + (isFy ? ' fy' : '');
      if (!r) return td;
      const val = isPct ? r.yoy : r.value;
      td.textContent = isPct ? pc(val) : fv(it.unit, val);
      if (/^derived|^implied|^= FY|earlier basis|split-adj/.test(r.source || '')) td.classList.add('der');
      if (val != null && val < 0) td.classList.add('neg');
      td.title = r.source || '';
      return td;
    };
    years.forEach((y) => {
      const tr = document.createElement('tr'); const c0 = document.createElement('td'); c0.textContent = 'FY' + String(y).slice(2); tr.append(c0);
      [1, 2, 3, 4].forEach((q) => tr.append(cell(qy.find((r) => r.fy === y && r.q === q), false)));
      tr.append(cell(fy.find((r) => r.fy === y), true)); tb.append(tr);
    });
    tbl.append(tb); el('hist-table').replaceChildren(tbl);
    el('hist-note').textContent = it.note ? 'Notes: ' + it.note + '.' : '';
  }
  function drawGrid() {
    const hs = dash.data('history'), its = dash.data('history_items'); const grid = el('hist-grid');
    if (hs.status === 'error' || its.status === 'error') return tw.fail(grid);
    if (!tw.ready(hs) || !tw.ready(its) || window.twActive !== 'history') return;
    index(hs, its);
    const secs = [...new Set(idx.list.map((m) => m.section))];
    const sel = el('hist-section');
    if (sel.options.length !== secs.length + 1) {
      sel.replaceChildren(new Option('All sections (' + idx.list.length + ')', 'all'), ...secs.map((s) => new Option(s + ' (' + idx.list.filter((m) => m.section === s).length + ')', s)));
      sel.value = st.sec;
    }
    const q = st.q.toLowerCase();
    const list = idx.list.filter((m) => (st.sec === 'all' || m.section === st.sec) && (!q || m.label.toLowerCase().includes(q)));
    const show = list.slice(0, st.shown);
    const nodes = []; let last = null;
    show.forEach((m) => {
      if (m.section !== last && st.sec === 'all') { const h = document.createElement('h3'); h.className = 'twh-sec'; h.textContent = m.section; nodes.push(h); last = m.section; }
      const b = document.createElement('button'); b.type = 'button'; b.className = 'twh-mini' + (m.item === st.item ? ' is-sel' : '');
      let pts = series(m, st.freq, ratioUnit(m.unit) ? 'level' : st.meas), alt = '';
      if (!pts.some((r) => r.y != null)) { const o = st.freq === 'FY' ? 'Q' : 'FY'; pts = series(m, o, ratioUnit(m.unit) ? 'level' : st.meas); alt = o === 'FY' ? ' · fiscal years only' : ' · quarters only'; }
      const lastPt = [...pts].reverse().find((r) => r.y != null);
      const l = document.createElement('span'); l.className = 'l'; l.textContent = m.label; l.title = m.label;
      const v = document.createElement('span'); v.className = 'v'; v.textContent = lastPt ? (st.meas === 'yoy' && !ratioUnit(m.unit) ? pc(lastPt.y) : fv(m.unit, lastPt.y)) : '—';
      const s = document.createElement('span'); s.className = 's'; s.textContent = (lastPt ? lastPt.period : '') + ' · since ' + m.first + alt;
      const c = document.createElement('div'); c.className = 'twh-spark';
      b.append(l, v, c, s);
      b.addEventListener('click', () => { st.item = m.item; drawDetail(); grid.querySelectorAll('.is-sel').forEach((x) => x.classList.remove('is-sel')); b.classList.add('is-sel'); el('hist-detail-card').scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      nodes.push(b); b._pts = pts; b._u = m.unit;
    });
    if (!list.length) { const p = document.createElement('p'); p.className = 'tw-empty'; p.textContent = 'No line items match.'; nodes.push(p); }
    grid.replaceChildren(...nodes);
    grid.querySelectorAll('.twh-mini').forEach((b) => bars(b.querySelector('.twh-spark'), b._pts.slice(b._pts.length && b._pts[0].freq === 'FY' ? -11 : -44), b._u, { h: 44, mini: true }));
    const more = el('hist-more'); more.hidden = list.length <= st.shown; more.textContent = 'Show more (' + (list.length - st.shown) + ' left)';
  }
  const all = () => { drawDetail(); drawGrid(); };
  document.querySelectorAll('#history [data-freq]').forEach((b) => b.addEventListener('click', () => { st.freq = b.dataset.freq; document.querySelectorAll('#history [data-freq]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); all(); }));
  document.querySelectorAll('#history [data-meas]').forEach((b) => b.addEventListener('click', () => { st.meas = b.dataset.meas; document.querySelectorAll('#history [data-meas]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); all(); }));
  el('hist-section').addEventListener('change', (e) => { st.sec = e.target.value; st.shown = PAGE; drawGrid(); });
  el('hist-q').addEventListener('input', (e) => { st.q = e.target.value.trim(); st.shown = PAGE; drawGrid(); });
  el('hist-more').addEventListener('click', () => { st.shown += PAGE * 2; drawGrid(); });
  dash.onData(all); window.addEventListener('tw-show', all);
})();
