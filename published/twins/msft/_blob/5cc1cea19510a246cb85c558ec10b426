/* Multi-horizon backtest card (MP pilot, 2026-12-02). Loads after proj.js; needs the `backtest_h` dataset
   (analysis/export_backtest_h.py, from analysis/backtest_horizons.py). From each past release the twin was re-estimated on the
   data public the day before and run forward with today's structure and behaviour rules; each row scores its median and 80%
   range at 1 to 8 quarters ahead against the first reported figure.
   Adds a card at the top of the Backtest tab and a one-line score under the projection table. Does nothing without the dataset. */
(() => {
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const css = `
.twb { border-collapse: collapse; width: max-content; min-width: 100%; font-size: var(--cds-font-size-caption); font-variant-numeric: tabular-nums; }
.twb th, .twb td { padding: 5px 10px; border-bottom: 1px solid var(--color-border-line); text-align: right; white-space: nowrap; }
.twb th:first-child, .twb td:first-child { text-align: left; }
.twb thead th { color: var(--color-fg-muted); font-weight: var(--cds-font-weight-medium); }
.twb .v { color: var(--color-fg); }
.twb .s { color: var(--color-fg-muted); font-size: 11px; }
.twb .lo { color: var(--color-warn); }
.twb-ctrl { display: flex; flex-wrap: wrap; gap: var(--cds-gap-sm); align-items: center; }
`;
  const st = el('style'); st.textContent = css; (document.querySelector('.tw') || document.body).prepend(st);
  const pct = (v, d = 1) => (v == null || !isFinite(v) ? '—' : v.toFixed(d) + '%');
  const sgn = (v) => (v == null || !isFinite(v) ? '—' : (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(1) + '%');
  const money = (v) => { const a = Math.abs(v), s = v < 0 ? '−' : ''; return a >= 1000 ? s + '$' + (a / 1000).toFixed(1) + 'bn' : s + '$' + a.toFixed(0) + 'm'; };
  const fmt = (v, u) => (v == null || !isFinite(v) ? '—' : u === 'usd_mm' ? money(v) : u === 'usd' ? '$' + v.toFixed(2) : v.toLocaleString(undefined, { maximumFractionDigits: 2 }));
  const qlab = (d) => { const x = new Date(d); return 'Q' + (Math.floor(x.getUTCMonth() / 3) + 1) + ' ' + String(x.getUTCFullYear()).slice(2); };
  let built = false, line = null, hz = 4;

  function host() {
    let s = document.getElementById('backtest');
    if (s) return s;
    const b = [...document.querySelectorAll('.tw-tab')].find((t) => /backtest/i.test(t.textContent));
    return b ? document.getElementById(b.dataset.page) : null;
  }
  function shell(d) {
    const sec = host(); if (!sec || built) return null;
    built = true;
    const meta = d.find((r) => r.kind === 'meta') || {};
    const c = el('div', 'tw-card'); c.id = 'bth-card';
    c.append(el('h2', null, 'How the projections have scored, 1 to 8 quarters out'));
    c.append(el('p', 'tw-note', meta.note || ''));
    const box = el('div', 'tw-table-box'); box.id = 'bth-table'; box.dataset.source = 'backtest_h'; box.style.maxHeight = 'none'; c.append(box);
    const ctrl = el('div', 'twb-ctrl');
    const sl = el('select', 'tw-sel'); sl.id = 'bth-line'; sl.setAttribute('aria-label', 'Line');
    const sh = el('select', 'tw-sel'); sh.id = 'bth-h'; sh.setAttribute('aria-label', 'Horizon');
    for (let h = 1; h <= 8; h++) sh.append(new Option(h + (h === 1 ? ' quarter ahead (nowcast)' : ' quarters ahead'), String(h)));
    sh.value = String(hz);
    sl.addEventListener('change', () => { line = sl.value; chart(); });
    sh.addEventListener('change', () => { hz = +sh.value; chart(); });
    ctrl.append(sl, sh); c.append(ctrl);
    c.append(el('p', 'tw-note', 'Each dot is the reported figure; the line and band are what the twin projected for that quarter from the release the chosen number of quarters earlier.'));
    const ch = el('div', 'tw-chart'); ch.id = 'bth-chart'; ch.dataset.source = 'backtest_h'; c.append(ch);
    sec.prepend(c);
    return c;
  }
  function table(d) {
    const box = document.getElementById('bth-table'); if (!box) return;
    const sc = d.filter((r) => r.kind === 'score');
    const lines = [...new Map(sc.map((r) => [r.leaf, r.label])).entries()];
    const sl = document.getElementById('bth-line');
    if (sl && !sl.options.length) { lines.forEach(([k, l]) => sl.append(new Option(l, k))); line = lines.length ? lines[0][0] : null; }
    const t = el('table', 'twb'); const hd = el('thead'); const hr = el('tr');
    hr.append(el('th', null, 'Line · quarters ahead'));
    for (let h = 1; h <= 8; h++) hr.append(el('th', null, String(h)));
    hd.append(hr); t.append(hd);
    const bd = el('tbody');
    lines.forEach(([leaf, label]) => {
      const tr = el('tr'); tr.append(el('td', null, label));
      for (let h = 1; h <= 8; h++) {
        const r = sc.find((x) => x.leaf === leaf && x.h === h); const td = el('td');
        if (r) {
          const i = d.indexOf(r);
          const v = el('div', 'v', pct(r.mape)); v.dataset.source = 'backtest_h'; v.dataset.field = 'mape'; v.dataset.row = String(i);
          const s = el('div', 's' + (r.coverage80 < 0.6 ? ' lo' : ''), 'bias ' + sgn(r.bias) + ' · in range ' + Math.round(100 * r.coverage80) + '% · n ' + r.n);
          td.append(v, s);
        } else td.textContent = '—';
        tr.append(td);
      }
      bd.append(tr);
    });
    t.append(bd); box.replaceChildren(t);
  }
  function chart() {
    const box = document.getElementById('bth-chart'); const ds = dash.data('backtest_h');
    if (!box || !ds || ds.status !== 'ok' || box.closest('[hidden]')) return;
    const pts = ds.data.filter((r) => r.kind === 'point' && r.leaf === line && r.h === hz && r.actual != null).sort((a, b) => (a.quarter < b.quarter ? -1 : 1));
    box.replaceChildren();
    if (!pts.length) { box.append(el('p', 'tw-empty', 'No scored quarters at this horizon yet.')); return; }
    const u = pts[0].unit, W = Math.max(300, box.clientWidth), H = 260, mB = 24;
    const ys = pts.flatMap((r) => [r.p10, r.p90, r.actual]);
    const y = d3.scaleLinear([d3.min(ys) * 0.98, d3.max(ys) * 1.02], [H - mB, 10]).nice(5);
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const pr = svg.append('text').attr('font-size', 11).text(fmt(y.domain()[1], u)); const mL = Math.ceil(pr.node().getComputedTextLength()) + 10; pr.remove();
    const x = d3.scalePoint(pts.map((r) => r.quarter), [mL + 10, W - 14]);
    svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('x1', mL).attr('x2', W - 8).attr('y1', y).attr('y2', y).attr('stroke', 'var(--cds-chart-grid)');
    svg.append('g').selectAll('text').data(y.ticks(5)).join('text').attr('x', mL - 6).attr('y', y).attr('dy', '0.32em').attr('text-anchor', 'end').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((v) => fmt(v, u));
    const every = Math.max(1, Math.ceil(pts.length / Math.max(2, Math.floor((W - mL) / 60))));
    svg.append('g').selectAll('text').data(pts.filter((r, i) => (pts.length - 1 - i) % every === 0)).join('text').attr('x', (r) => x(r.quarter)).attr('y', H - 6).attr('text-anchor', 'middle').attr('font-size', 11).attr('fill', 'var(--color-fg-muted)').text((r) => qlab(r.quarter));
    svg.append('path').datum(pts).attr('fill', dash.colors[0]).attr('fill-opacity', 0.18).attr('d', d3.area().x((r) => x(r.quarter)).y0((r) => y(r.p10)).y1((r) => y(r.p90)));
    svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', dash.colors[0]).attr('stroke-width', 2).attr('d', d3.line().x((r) => x(r.quarter)).y((r) => y(r.p50)));
    svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (r) => x(r.quarter)).attr('cy', (r) => y(r.actual)).attr('r', 3.5)
      .attr('fill', (r) => (r.actual >= r.p10 && r.actual <= r.p90 ? 'var(--color-fg)' : 'var(--color-bad)'));
    const t = tw.tip(box);
    svg.append('rect').attr('x', mL).attr('y', 0).attr('width', W - mL).attr('height', H).attr('fill', 'transparent')
      .on('mousemove', (ev) => {
        const [mx] = d3.pointer(ev); const r = pts.reduce((b, p) => (Math.abs(x(p.quarter) - mx) < Math.abs(x(b.quarter) - mx) ? p : b), pts[0]);
        t.replaceChildren(el('div', 'k', qlab(r.quarter) + ' · projected at the ' + qlab(r.origin) + ' release'), el('div', null, 'Twin ' + fmt(r.p50, u) + ' (' + fmt(r.p10, u) + ' – ' + fmt(r.p90, u) + ')'), el('div', null, 'Reported ' + fmt(r.actual, u) + ' · error ' + sgn((r.p50 / r.actual - 1) * 100)));
        const rc = box.getBoundingClientRect(); tw.place(box, t, ev.clientX - rc.left, ev.clientY - rc.top);
      })
      .on('mouseleave', () => { t.hidden = true; });
  }
  function projLine(d) {
    const card = document.getElementById('proj-card'); if (!card || card.querySelector('#bth-sum')) return;
    const sc = d.filter((r) => r.kind === 'score'); if (!sc.length) return;
    const lead = sc[0].leaf, by = (h) => sc.find((r) => r.leaf === lead && r.h === h);
    const a = by(1), b = by(4), c = by(8);
    const p = el('p', 'tw-note'); p.id = 'bth-sum';
    const parts = [a, b, c].filter(Boolean).map((r) => r.h + 'q ahead ' + pct(r.mape) + ' (in range ' + Math.round(100 * r.coverage80) + '%)');
    p.append('Track record, ' + sc[0].label.toLowerCase() + ', mean error of the median from past releases: ' + parts.join(' · ') + '. ');
    const go = el('button', 'twf-link', 'Backtest →'); go.type = 'button';
    go.addEventListener('click', () => { const s = host(); const tb = s && document.getElementById('tab-' + s.id); if (tb) tb.click(); else if (window.twfOpen) window.twfOpen('backtest'); });
    p.append(go); card.append(p);
  }
  function all() {
    const ds = dash.data('backtest_h'); if (!ds || ds.status !== 'ok' || !ds.data.length) return;
    shell(ds.data); table(ds.data); projLine(ds.data); chart();
  }
  dash.onData(() => { try { all(); } catch (e) { console.error('backtest_h', e); } });
  window.addEventListener('tw-show', () => { try { chart(); } catch (e) { console.error('backtest_h', e); } });
})();
