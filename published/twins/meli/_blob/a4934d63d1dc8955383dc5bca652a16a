
window.twGrowth = (() => {
  // Growth rates for every level line item (dollars, counts, users, per-unit dollars, indices).
  // Ratios, margins, shares, rates and already-growth series are left out. A rate is n/m when its base is zero or negative.
  const LEVEL = /^(usd|count|users|people|shares|hours|bn_|impressions|gw|items|number|index|local_currency|nights|rn_|orders|trips|thousand|members|subs|dau|mau|bookings|eur|gbp|jpy|brl)/i;
  const NOT_UNIT = /ratio|pct|percent|mult|bps|yoy|qoq|share_of|rate$/i;
  const NOT_NAME = /(^|[._])(rate|share|penetration|multiple|margin|mix|pct|ratio|yoy|qoq|growth|elasticity|beta|z)([._]|$)|_rate$|_share$|_yoy|_qoq|_pct$|_margin$|_mix$/i;
  const ABBR = { oi: 'operating income', rnd: 'R&D', gna: 'G&A', ppe: 'PP&E', tac: 'TAC', cor: 'cost of revenue', mkt: 'marketing', dep: 'depreciation', amort: 'amortization', opex: 'opex', capex: 'capex', fcf: 'FCF', ocf: 'operating cash flow', rev: 'revenue', eps: 'EPS', sbc: 'SBC' };
  const human = (s) => String(s).replace(/[._:]+/g, ' ').replace(/\s+/g, ' ').trim().replace(/^\w/, (c) => c.toUpperCase());
  const ym = (d) => String(d).slice(0, 7);
  const shift = (k, m) => { let y = +k.slice(0, 4), mo = +k.slice(5, 7) + m; while (mo < 1) { mo += 12; y--; } while (mo > 12) { mo -= 12; y++; } return y + '-' + String(mo).padStart(2, '0'); };
  const num = (v) => (v == null || v === '' ? null : (isFinite(+v) ? +v : null));
  const g = (a, b) => (a != null && b != null && b > 0 && a >= 0 ? a / b - 1 : null);
  const isLevel = (unit, name, vals) => {
    if (NOT_NAME.test(name || '')) return false;
    if (unit) { if (NOT_UNIT.test(unit)) return false; if (LEVEL.test(unit)) return true; }
    const v = vals.filter((x) => x != null);
    if (!v.length) return false;
    if (!unit && v.every((x) => Math.abs(x) <= 1)) return false;
    return !unit || /usd|count|mm|bn|000/.test(unit);
  };
  const usable = (pts) => { const v = pts.map((p) => p.v).filter((x) => x != null); return v.length >= 2 && v.filter((x) => x <= 0).length <= v.length * 0.25; };
  function rates(it) {
    const by = new Map(it.pts.map((p) => [p.k, p]));
    const yo = (k) => { const p = by.get(k), b = by.get(shift(k, -12)); return p && b ? g(p.v, b.v) : null; };
    return it.pts.map((p, i) => {
      const b = by.get(shift(p.k, -12)), q = it.freq === 'Q' ? by.get(shift(p.k, -3)) : null;
      const y = yo(p.k), y1 = yo(shift(p.k, -12)), y2 = yo(shift(p.k, -24));
      const lo = b && p.lo != null ? g(p.lo, b.v) : null, hi = b && p.hi != null ? g(p.hi, b.v) : null;
      return {
        id: it.key + '|' + p.d, key: it.key, group: it.group, label: it.label, unit: it.unit || '', order: it.order, quarter: p.d, freq: it.freq, basis: p.basis, value: p.v,
        qoq: q ? g(p.v, q.v) : null, yoy: y, yoy_lo: lo, yoy_hi: hi,
        stack2: y != null && y1 != null ? y + y1 : null, stack3: y != null && y1 != null && y2 != null ? y + y1 + y2 : null,
      };
    });
  }
  const push = (out, it) => { it.pts.sort((a, b) => (a.k < b.k ? -1 : 1)); if (usable(it.pts) && isLevel(it.unit, it.name, it.pts.map((p) => p.v))) { const r = rates(it); if (r.some((x) => x.yoy != null || x.qoq != null)) out.push(...r); } };

  function fromSeries(series, tree, nowcast, out) {
    const node = new Map((tree || []).map((n) => [n.leaf, n]));
    const base = (m) => String(m).split('@')[0];
    const nc = new Map((nowcast || []).map((r) => [base(r.metric) + '|' + ym(r.quarter), r]));
    const ncQ = new Set((nowcast || []).map((r) => ym(r.quarter)));
    const ncL = new Map((nowcast || []).map((r) => [base(r.metric), r]));
    const byLeaf = new Map();
    (series || []).forEach((r) => { if (!byLeaf.has(r.leaf)) byLeaf.set(r.leaf, []); byLeaf.get(r.leaf).push(r); });
    byLeaf.forEach((rows, leaf) => {
      const n = node.get(leaf), m = ncL.get(leaf);
      const it = { key: leaf, name: leaf, group: 'Driver tree', label: n ? n.label : m ? m.label : human(leaf), unit: n ? n.unit : m ? m.unit : '', order: n && n.rank != null ? +n.rank : 9999, freq: 'Q', pts: [] };
      rows.forEach((r) => {
        const k = ym(r.quarter), o = nc.get(leaf + '|' + k), rep = num(r.reported);
        if (o) { it.pts.push({ k, d: r.quarter, v: num(o.p50), lo: num(o.p10), hi: num(o.p90), basis: 'nowcast' }); return; }
        const fut = !!r.nowcast && rep == null;
        it.pts.push({ k, d: r.quarter, v: rep != null ? rep : num(r.p50), lo: fut ? num(r.p10) : null, hi: fut ? num(r.p90) : null, basis: rep != null ? 'reported' : fut ? (ncQ.has(k) ? 'nowcast' : 'forecast') : 'twin' });
      });
      push(out, it);
    });
  }
  function qEnd(col) {
    let m = /^Q([1-4])\s*FY\s*(\d{4})$/i.exec(col); if (m) return { k: m[2] + '-' + String(3 * m[1]).padStart(2, '0'), freq: 'Q' };
    m = /^Q([1-4])\s*'?(\d{2})$/i.exec(col); if (m) return { k: '20' + m[2] + '-' + String(3 * m[1]).padStart(2, '0'), freq: 'Q' };
    m = /^FY\s*(\d{4})$/i.exec(col); if (m) return { k: m[1] + '-12', freq: 'FY' };
    return null;
  }
  const endOf = (k) => { const [y, m] = k.split('-').map(Number); return new Date(Date.UTC(y, m, 0)).toISOString().slice(0, 10); };
  function fromQuarterly(rows, out) {
    if (!rows || !rows.length) return;
    if ('line' in rows[0] && 'col' in rows[0]) {
      const items = new Map();
      rows.forEach((r) => {
        if (/commit/i.test(r.table || '')) return;
        const p = qEnd(r.col); if (!p) return;
        const key = 'fin:' + (r.table || '') + ':' + r.line + ':' + (r.unit || '') + ':' + p.freq;
        if (!items.has(key)) items.set(key, { key, name: r.line, group: 'Reported financials', label: r.line + (p.freq === 'FY' ? ' (fiscal year)' : '') + (r.unit === 'usd' || r.unit === 'shares_mm' ? ' · ' + r.unit.replace('_mm', '') : ''), unit: r.unit, order: (+r.order || 0) + (p.freq === 'FY' ? 1000 : 0), freq: p.freq, pts: [] });
        items.get(key).pts.push({ k: p.k, d: endOf(p.k), v: num(r.value), basis: 'reported' });
      });
      items.forEach((it) => push(out, it));
      return;
    }
    const dateCol = ['period_end', 'quarter_end', 'date'].find((c) => c in rows[0]); if (!dateCol) return;
    const cols = Object.keys(rows[0]).filter((c) => c !== dateCol && rows.some((r) => num(r[c]) != null && typeof r[c] !== 'boolean'));
    cols.forEach((c, i) => {
      const it = { key: 'fin:' + c, name: c, group: 'Reported financials', label: human(c.split('_').map((w) => ABBR[w] || w).join(' ')), unit: '', order: i, freq: 'Q', pts: [] };
      rows.forEach((r) => { const k = ym(r[dateCol]); if (/^\d{4}-\d{2}$/.test(k)) it.pts.push({ k, d: String(r[dateCol]).slice(0, 10), v: num(r[c]), basis: 'reported' }); });
      push(out, it);
    });
  }
  function fromUnit(rows, out) {
    const items = new Map();
    (rows || []).forEach((r) => {
      const base = r.leaf || r.key; if (!base || !r.quarter || /100|pct|share|ratio|rate/i.test(r.basis || '')) return;
      const key = 'unit:' + [base, r.segment, r.basis].filter(Boolean).join(':');
      if (!items.has(key)) items.set(key, { key, name: base, group: 'Unit economics', label: (r.label || human(base)) + (r.segment ? ' · ' + r.segment : '') + (r.basis ? (r.basis === 'unit' ? ' · per unit' : ' (' + r.basis + ')') : ''), unit: r.unit || '', order: items.size, freq: 'Q', pts: [] });
      const fut = !!r.nowcast;
      items.get(key).pts.push({ k: ym(r.quarter), d: r.quarter, v: num(r.reported != null ? r.reported : r.p50), lo: fut ? num(r.p10) : null, hi: fut ? num(r.p90) : null, basis: fut ? 'nowcast' : r.reported != null ? 'reported' : 'twin' });
    });
    items.forEach((it) => push(out, it));
  }
  function fromDatapoints(rows, out) {
    const items = new Map();
    (rows || []).forEach((r) => {
      const v = num(r.value); if (v == null || !r.series || !r.period_end) return;
      const s = r.period_start ? (Date.parse(r.period_end) - Date.parse(r.period_start)) / 864e5 : 0;
      const freq = s <= 1 ? 'Q' : s >= 80 && s <= 100 ? 'Q' : s >= 350 && s <= 380 ? 'FY' : null;
      if (!freq) return;
      const k = ym(r.period_end); if (freq === 'Q' && s <= 1 && ![3, 6, 9, 12].includes(+k.slice(5))) return;
      const key = 'dp:' + r.series + ':' + (r.unit || '') + ':' + freq + (s <= 1 ? ':pt' : '');
      if (!items.has(key)) items.set(key, { key, name: r.series, group: 'Datapoints', label: human(r.series) + (freq === 'FY' ? ' (annual)' : '') + (r.unit ? ' · ' + r.unit : ''), unit: r.unit || '', order: 0, freq, pts: [], seen: new Map() });
      const it = items.get(key), prev = it.seen.get(k);
      if (prev && String(prev.known) >= String(r.known_at || '')) return;
      const p = { k, d: String(r.period_end).slice(0, 10), v, basis: r.grade === 'A' ? 'reported' : 'third-party', known: r.known_at || '' };
      if (prev) it.pts[it.pts.indexOf(prev)] = p; else it.pts.push(p);
      it.seen.set(k, p);
    });
    [...items.values()].sort((a, b) => a.label.localeCompare(b.label)).forEach((it, i) => { it.order = i; push(out, it); });
  }
  function fromHistory(rows, items, out) {
    if (!rows || !items) return;
    const SEC = ['Income statement', 'Segments', 'KPIs', 'Calculated', 'Cash flow', 'Balance sheet'];
    const meta = new Map(items.map((m, i) => [m.item, { ...m, i }]));
    const by = new Map();
    rows.forEach((r) => { if (r.freq === 'FY' || !r.end || r.value == null) return; if (!by.has(r.item)) by.set(r.item, []); by.get(r.item).push(r); });
    by.forEach((rs, item) => {
      const m = meta.get(item); if (!m || m.kind === 'rate' || m.kind === 'per_share' && m.unit !== 'usd_per_share') return;
      const it = { key: 'h:' + item, name: m.label, group: 'Reported history', label: m.label + (SEC.indexOf(m.section) > 1 ? ' · ' + m.section : ''), unit: m.unit || '', order: Math.max(0, SEC.indexOf(m.section)) * 10000 + m.i, freq: 'Q', pts: [] };
      rs.forEach((r) => it.pts.push({ k: ym(r.end), d: r.end, v: num(r.value), basis: /^(derived|implied|= FY)/.test(r.source || '') ? 'derived' : 'reported' }));
      push(out, it);
    });
  }
  function lines(d) {
    const out = [];
    const safe = (fn, ...a) => { try { fn(...a, out); } catch (e) { /* one malformed source must not blank the page */ } };
    safe(fromHistory, d.history, d.history_items);
    safe(fromSeries, d.series, d.tree, d.nowcast);
    safe(fromQuarterly, d.quarterly);
    safe(fromUnit, d.unit);
    safe(fromDatapoints, d.datapoints);
    return out;
  }
  function now(gl, nowcast) {
    const tree = gl.filter((r) => r.group === 'Driver tree');
    const idx = new Map(tree.map((r) => [r.key + '|' + ym(r.quarter), r]));
    const keys = new Set(tree.map((x) => x.key));
    return (nowcast || []).filter((n) => keys.has(String(n.metric).split('@')[0])).sort((a, b) => (a.order ?? 99) - (b.order ?? 99)).map((n) => {
      const m = String(n.metric).split('@')[0], r = idx.get(m + '|' + ym(n.quarter)) || {};
      const hist = tree.filter((x) => x.key === m && (x.basis === 'reported' || x.basis === 'twin') && ym(x.quarter) < ym(n.quarter));
      const last = hist.filter((x) => x.basis === 'reported').pop() || hist.pop() || {};
      const pc = (v) => (v == null ? 'n/m' : (v >= 0 ? '+' : '') + (v * 100).toFixed(1) + '%');
      return {
        metric: n.metric, label: n.label, unit: n.unit, quarter: n.quarter, value: num(n.p50),
        qoq: r.qoq ?? null, yoy: r.yoy ?? null, yoy_range: r.yoy_lo != null && r.yoy_hi != null ? pc(r.yoy_lo) + ' to ' + pc(r.yoy_hi) : 'n/m',
        stack2: r.stack2 ?? null, stack3: r.stack3 ?? null, last_yoy: last.yoy ?? null, last_quarter: last.quarter ?? null,
      };
    });
  }
  return { lines, now, human };
})();
