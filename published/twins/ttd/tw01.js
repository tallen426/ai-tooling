
/* Shared axis fix (twx): time axes get one tick per fiscal year on long spans and one per quarter on short ones,
   and a '%Y' label on a quarter boundary names the quarter, so no axis prints the same year twice.
   TWX_FYE is the fiscal year-end month (12 = December; MSFT = 6). */
window.TWX_FYE = 12;
(() => {
  if (!window.d3 || d3.__twx) return; d3.__twx = true;
  const FYE = window.TWX_FYE || 12, S = FYE % 12;
  const isQStart = (d) => d instanceof Date && d.getUTCDate() === 1 && d.getUTCHours() === 0 && d.getUTCMinutes() === 0 && (d.getUTCMonth() - S + 12) % 3 === 0;
  const fyOf = (d) => (S > 0 && d.getUTCMonth() >= S ? d.getUTCFullYear() + 1 : d.getUTCFullYear());
  const yy = (y) => String(y).slice(2);
  const label = (d) => {
    const q = Math.floor(((d.getUTCMonth() - S + 12) % 12) / 3) + 1, y = fyOf(d);
    if (q === 1 && step !== 3) return FYE === 12 ? String(y) : 'FY' + yy(y);
    return FYE === 12 ? 'Q' + q + ' ' + yy(y) : 'Q' + q + ' FY' + yy(y);
  };
  let step = 12;
  const of = d3.utcFormat;
  d3.utcFormat = function (spec) {
    const f = of.apply(this, arguments);
    if (spec !== '%Y') return f;
    return (d) => { const x = d instanceof Date ? d : new Date(d); return isQStart(x) ? label(x) : f(x); };
  };
  const bounds = (a, b, stepM) => { const out = []; const s = new Date(a); let y = s.getUTCFullYear(), m = s.getUTCMonth();
    m = S + Math.floor(((m - S + 12) % 12) / stepM) * stepM; if (m >= 12) { m -= 12; } if (Date.UTC(y, m, 1) > a + 864e5 * 40) y -= 1;
    for (let i = 0; i < 400; i++) { const t = Date.UTC(y, m, 1); if (t > b) break; if (t >= a) out.push(new Date(t)); m += stepM; while (m >= 12) { m -= 12; y += 1; } }
    return out; };
  const patch = (sc) => {
    const t0 = sc.ticks, c0 = sc.copy;
    sc.ticks = function (arg) {
      if (arg == null || typeof arg === 'number') {
        const [a, b] = sc.domain().map(Number); const n = Math.max(1, arg == null ? 10 : arg); const span = (b - a) / (365.25 * 864e5);
        let tk = null;
        step = 12; if (span >= 2) tk = bounds(a, b, 12); else if (span >= 0.45) { tk = bounds(a, b, 3); step = 3; }
        if (tk && tk.length) { const k = Math.ceil(tk.length / n); return tk.filter((d, i) => (tk.length - 1 - i) % k === 0); }
      }
      return t0.apply(sc, arguments);
    };
    sc.copy = function () { return patch(c0.apply(sc, arguments)); };
    return sc;
  };
  const os = d3.scaleUtc;
  d3.scaleUtc = function () { return patch(os.apply(this, arguments)); };
  window.twxLabel = label;
})();
