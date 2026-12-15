/* Projection table for the Thesis tab (MP pilot, 2026-12-02). Loads after front.js; needs the `projections` dataset
   (analysis/export_projections.py). Rows are the company's KPIs and line items; columns are the last reported quarter,
   the quarters to Q4 27 and fiscal years FY26 to FY28. Each cell is the twin's median with its 80% range; fiscal-year
   cells carry the Street figure where one is held. A toggle switches every cell to growth on the year before.
   Sits at the top of the Thesis tab, above the end-2027 price block; on pages without the dataset it does nothing. */
(() => {
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const css = `
.twp-ctrl { display: flex; flex-wrap: wrap; gap: var(--cds-gap-md); align-items: center; }
.twp-ctrl label { display: inline-flex; gap: var(--cds-gap-xs); align-items: center; font-size: var(--cds-font-size-caption); color: var(--color-fg-muted); cursor: pointer; }
.twp-box { overflow-x: auto; max-height: none; }
.twp-seg { display: inline-flex; gap: 2px; padding: 2px; border: 1px solid var(--color-border-line); border-radius: var(--cds-radius); background: var(--color-bg); }
.twp-seg button { appearance: none; border: 0; background: none; font: inherit; font-size: var(--cds-font-size-caption); color: var(--color-fg-muted); padding: 2px var(--cds-pad-md); border-radius: calc(var(--cds-radius) - 2px); cursor: pointer; }
.twp-seg button[aria-pressed="true"] { background: var(--color-panel); color: var(--color-fg); box-shadow: inset 0 0 0 1px var(--color-border-line); }
.twp { border-collapse: collapse; width: max-content; min-width: 100%; font-size: var(--cds-font-size-caption); font-variant-numeric: tabular-nums; }
.twp th, .twp td { padding: 5px 10px; border-bottom: 1px solid var(--color-border-line); text-align: right; vertical-align: top; white-space: nowrap; }
.twp th:first-child, .twp td:first-child { text-align: left; position: sticky; left: 0; background: var(--color-panel); z-index: 1; min-width: 15rem; max-width: 19rem; white-space: normal; }
.twp thead th { color: var(--color-fg-muted); font-weight: var(--cds-font-weight-medium); position: sticky; top: 0; background: var(--color-panel); z-index: 2; }
.twp thead th:first-child { z-index: 3; }
.twp .fy { border-left: 1px solid var(--color-border-line); }
.twp .last { color: var(--color-fg-muted); }
.twp td.last .v { color: var(--color-fg); }
.twp .sec td { padding-top: 14px; color: var(--color-fg-muted); text-transform: uppercase; letter-spacing: .04em; font-size: 11px; border-bottom: 0; }
.twp .v { font-size: var(--cds-font-size-body); color: var(--color-fg); }
.twp .r { color: var(--color-fg-muted); font-size: 11px; }
.twp .st { font-size: 11px; color: var(--color-fg-muted); }
.twp .est { font-style: italic; }
.twp .neg { color: var(--color-bad); }
.twp .sub td:first-child { padding-left: 22px; color: var(--color-fg-muted); }
.twp.norange .r { display: none; }
.twp tbody tr:hover td { background: color-mix(in srgb, var(--color-fg) 4%, var(--color-panel)); }
.twp-h { margin: var(--cds-gap-sm) 0 0; font-family: var(--font-anthropic-serif); font-weight: 400; font-size: var(--cds-font-size-heading); }
`;
  const st = el('style'); st.textContent = css; (document.querySelector('.tw') || document.body).prepend(st);

  const money = (v) => { const a = Math.abs(v), s = v < 0 ? '−' : ''; return a >= 1000 ? s + '$' + (a / 1000).toLocaleString(undefined, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + 'bn' : s + '$' + a.toLocaleString(undefined, { maximumFractionDigits: 0 }) + 'm'; };
  const fmt = (v, u) => {
    if (v == null || !isFinite(v)) return '—';
    if (u === 'usd_mm') return money(v);
    if (u === 'usd') return (v < 0 ? '−$' : '$') + Math.abs(v).toFixed(2);
    if (u === 'ratio') return (100 * v).toFixed(1) + '%';
    if (u === 'count_mm') return Math.round(v).toLocaleString() + 'm';
    return v.toLocaleString(undefined, { maximumFractionDigits: 2 });
  };
  const gfmt = (v, u) => (v == null || !isFinite(v) ? 'n/m' : (v >= 0 ? '+' : '−') + (u === 'pp' ? Math.abs(100 * v).toFixed(1) + 'pp' : Math.abs(100 * v).toFixed(1) + '%'));
  const mark = (e, i, f, src) => { e.dataset.source = src || 'projections'; e.dataset.field = f; e.dataset.row = String(i); return e; };
  // Dollar and count levels are stored in $mm / mm; the page check reads '$27.7bn' or '275m' as whole units, so level cells
  // are marked against projections_abs: the same rows with those fields in whole dollars and units (2026-12-07).
  const ABS = { usd_mm: 1e6, count_mm: 1e6 }, ABS_F = ['reported', 'p10', 'p50', 'p90', 'street'];
  const absSrc = (r, f) => (ABS[r.unit] && ABS_F.includes(f) ? 'projections_abs' : 'projections');
  if (window.dash && dash.calc) dash.calc('projections_abs', {
    inputs: ['projections'],
    title: 'Projection table in whole units',
    description: 'The projections dataset with dollar and count levels in whole dollars and whole units ($mm and mm times 1,000,000); growth fields unchanged. The table shows them as $bn, $m and m.',
    fn: (p) => (p || []).map((r) => { const k = ABS[r.unit]; if (!k) return r; const o = { ...r }; ABS_F.forEach((f) => { if (o[f] != null && isFinite(o[f])) o[f] = o[f] * k; }); return o; }),
  });
  let mode = 'level', ranges = true, built = false, card = null;

  function shell() {
    const th = document.getElementById('debates'); if (!th || built) return null;
    built = true;
    card = el('div', 'tw-card'); card.id = 'proj-card';
    const head = el('div', 'tw-row');
    const h = el('h2', null, 'What the twin projects'); h.id = 'proj-title';
    const ctrl = el('div', 'twp-ctrl');
    const seg = el('div', 'twp-seg'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Show');
    [['level', 'Values'], ['yoy', 'Growth on the year before']].forEach(([k, t]) => { const b = el('button', null, t); b.type = 'button'; b.dataset.m = k; b.setAttribute('aria-pressed', String(k === mode)); b.addEventListener('click', () => { mode = k; seg.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); draw(); }); seg.append(b); });
    const lab = el('label'); const cb = el('input'); cb.type = 'checkbox'; cb.checked = ranges; cb.addEventListener('change', () => { ranges = cb.checked; const t = card.querySelector('.twp'); if (t) t.classList.toggle('norange', !ranges); }); lab.append(cb, '80% ranges');
    ctrl.append(seg, lab); head.append(h, ctrl);
    const note = el('p', 'tw-note'); note.id = 'proj-note';
    note.textContent = 'Median of the simulated paths, 80% range beneath. Q3 26 is the last reported quarter (the filed figure; in italics where the company does not report the line on this basis, the twin\'s fit). Fiscal years add the quarters; FY26 includes the three reported quarters. Street is consensus for the year, from free sources until the vendor export.';
    const box = el('div', 'twp-box'); box.id = 'proj-box'; box.dataset.source = 'projections projections_abs';
    card.append(head, note, box);
    const stance = document.getElementById('db-stance');
    if (stance) stance.after(card); else th.prepend(card);
    const ph = el('h2', 'twp-h', 'End-2027 price'); ph.id = 'pt-head';
    const pb = document.getElementById('pt-block'); if (pb) pb.before(ph);
    return card;
  }

  function draw() {
    const d = dash.data('projections');
    if (!d || d.status === 'missing') return;
    if (!card && !shell()) return;
    const box = document.getElementById('proj-box');
    if (d.status === 'error') return tw.fail(box);
    if (d.status !== 'ok' || !d.data.length) return;
    const sc = document.getElementById('sc-card'); if (sc) sc.hidden = true;      // the Street figures live in this table now
    const ph = document.getElementById('pt-head'), pb = document.getElementById('pt-block'); if (ph && pb) ph.hidden = pb.hidden;
    const rows = d.data.map((r, i) => ({ ...r, i }));
    const periods = [...new Set(rows.map((r) => r.period))];
    const byLine = new Map();
    rows.forEach((r) => { if (!byLine.has(r.key)) byLine.set(r.key, { key: r.key, label: r.label, section: r.section, order: r.order, cells: {} }); byLine.get(r.key).cells[r.period] = r; });
    const lines = [...byLine.values()].sort((a, b) => a.order - b.order);
    const t = el('table', 'twp' + (ranges ? '' : ' norange'));
    const hr = el('tr'); hr.append(el('th', null, mode === 'level' ? 'Line' : 'Line · growth on the year before'));
    periods.forEach((p) => { const c = rows.find((r) => r.period === p); const th = el('th', (c.freq === 'FY' ? 'fy' : '') + (c.last ? ' last' : ''), p + (c.last ? ' reported' : '')); hr.append(th); });
    const thead = el('thead'); thead.append(hr); t.append(thead);
    const tb = el('tbody'); let sec = null;
    lines.forEach((ln) => {
      if (ln.section !== sec) { sec = ln.section; const sr = el('tr', 'sec'); const td = el('td', null, sec); td.colSpan = periods.length + 1; sr.append(td); tb.append(sr); }
      const tr = el('tr', ln.label.startsWith('  ') ? 'sub' : null); tr.dataset.key = ln.key;
      const any = Object.values(ln.cells)[0];
      tr.append(el('td', null, ln.label.trim() + (any.growth_only ? ' (growth)' : '')));
      periods.forEach((p) => {
        const r = ln.cells[p]; const td = el('td', (r && r.freq === 'FY' ? 'fy' : '') + (r && r.last ? ' last' : ''));
        if (!r) { tr.append(td); return; }
        const yo = mode === 'yoy' || r.growth_only;
        if (yo) {
          const v = mark(el('div', 'v' + (r.yoy_p50 < 0 ? ' neg' : ''), gfmt(r.yoy_p50, r.yoy_unit)), r.i, 'yoy_p50'); td.append(v);
          if (!r.last && r.yoy_p10 != null) td.append(el('div', 'r', gfmt(r.yoy_p10, r.yoy_unit) + ' to ' + gfmt(r.yoy_p90, r.yoy_unit)));
        } else if (r.last) {
          const rep = r.reported != null;
          td.append(mark(el('div', 'v' + (rep ? '' : ' est') + ((rep ? r.reported : r.p50) < 0 ? ' neg' : ''), fmt(rep ? r.reported : r.p50, r.unit)), r.i, rep ? 'reported' : 'p50', absSrc(r, rep ? 'reported' : 'p50')));
          if (!rep) td.title = 'Not reported on this basis: the twin\'s fit';
        } else {
          td.append(mark(el('div', 'v' + (r.p50 < 0 ? ' neg' : ''), fmt(r.p50, r.unit)), r.i, 'p50', absSrc(r, 'p50')));
          if (r.p10 != null) td.append(el('div', 'r', fmt(r.p10, r.unit) + ' – ' + fmt(r.p90, r.unit)));
        }
        if (r.street != null && !yo) {
          const gap = r.p50 / r.street - 1; const s = el('div', 'st'); s.title = r.street_source || '';
          s.append('Street ', mark(el('span', null, fmt(r.street, r.unit)), r.i, 'street', absSrc(r, 'street')), ' · twin ' + (gap >= 0 ? '+' : '−') + Math.abs(100 * gap).toFixed(1) + '%'); td.append(s);
        }
        tr.append(td);
      });
      tb.append(tr);
    });
    t.append(tb); box.replaceChildren(t);
  }
  dash.onData(() => { try { draw(); } catch (e) { console.error('projections', e); } });
})();
