
(() => {
  const sel = document.getElementById('history-metric');
  sel.addEventListener('change', () => draw());
  function draw() {
    const nc = dash.data('nowcast');
    const take = document.getElementById('takeaway');
    const cards = document.getElementById('kpis');
    if (!tw.ready(nc)) { if (nc.status === 'error') { tw.fail(cards); take.classList.remove('dash-skeleton'); } return; }
    take.classList.remove('dash-skeleton');
    const by = Object.fromEntries(nc.data.map((r) => [r.metric, r]));
    const rv = by['revenue.total'] || nc.data.slice().sort((a, b) => (a.order ?? 99) - (b.order ?? 99))[0];
    const q = tw.qlabel(rv.quarter);
    let s = `${q} nowcast: revenue ${tw.f(rv.unit, rv.p50)} (80% range ${tw.f(rv.unit, rv.p10)} to ${tw.f(rv.unit, rv.p90)}).`;
    if (rv.guide_mid) s += ` Guidance is ${tw.f(rv.unit, rv.guide_low)} to ${tw.f(rv.unit, rv.guide_high)}; the twin sits ${d3.format('+.1%')(rv.p50 / rv.guide_mid - 1)} from the midpoint.`;
    take.textContent = s;
    document.getElementById('frozen-text').textContent = rv.frozen_at ? `Forecast frozen ${d3.utcFormat('%b %-d, %Y')(new Date(rv.frozen_at))} on graph ${rv.frozen_graph}` + (rv.next_print ? `; scored when ${q} is reported (${rv.next_print})` : '') : 'No forecast frozen yet';
    cards.replaceChildren(...nc.data.slice().sort((a, b) => (a.order ?? 99) - (b.order ?? 99)).map((r) => {
      const k = r.metric, u = r.unit;
      const c = document.createElement('div'); c.className = 'tw-card'; c.id = 'kpi-' + k.replace(/\./g, '-');
      const l = document.createElement('div'); l.className = 'tw-kpi-label'; l.textContent = r.label + ' · ' + q;
      const v = document.createElement('div'); v.className = 'tw-kpi'; v.textContent = tw.f(u, r.p50);
      v.dataset.source = 'nowcast'; v.dataset.field = 'p50'; v.dataset.where = 'metric=' + encodeURIComponent(k);
      const rg = document.createElement('div'); rg.className = 'tw-range';
      const lo = document.createElement('span'); lo.textContent = tw.f(u, r.p10); lo.dataset.source = 'nowcast'; lo.dataset.field = 'p10'; lo.dataset.where = 'metric=' + encodeURIComponent(k);
      const hi = document.createElement('span'); hi.textContent = tw.f(u, r.p90); hi.dataset.source = 'nowcast'; hi.dataset.field = 'p90'; hi.dataset.where = 'metric=' + encodeURIComponent(k);
      rg.append('80% range ', lo, ' – ', hi);
      const dl = document.createElement('dl'); dl.className = 'tw-vs';
      [['Frozen forecast', 'frozen_p50'], ['Last quarter', 'naive'], ['Last yoy carried', 'seasonal'], ['Guidance midpoint', 'guide_mid'], [rv.baseline_label || 'Earlier run', 'baseline_p50']].forEach(([lab, fld]) => {
        if (r[fld] == null) return;
        const dt = document.createElement('dt'); dt.textContent = lab;
        const dd = document.createElement('dd'); dd.textContent = tw.f(u, r[fld]); dd.dataset.source = 'nowcast'; dd.dataset.field = fld; dd.dataset.where = 'metric=' + encodeURIComponent(k);
        dl.append(dt, dd);
      });
      c.append(l, v, rg, dl);
      if (r.caution) { const cp = document.createElement('p'); cp.className = 'tw-caution'; cp.textContent = r.caution; c.append(cp); }
      return c;
    }));
    if (!sel.options.length) {
      const tr = dash.data('tree');
      if (tw.ready(tr)) tr.data.slice().sort((a, b) => a.rank - b.rank || a.label.localeCompare(b.label)).forEach((n) => sel.append(new Option(n.label, n.leaf)));
      if (sel.options.length) sel.value = by['revenue.total'] ? 'revenue.total' : rv.metric;
    }
    const sr = dash.data('series'); const box = document.getElementById('history-chart');
    if (sr.status === 'error') return tw.fail(box);
    if (!tw.ready(sr) || window.twActive !== 'nowcast') return;
    const k = sel.value || rv.metric;
    const tr = dash.data('tree'); const node = tw.ready(tr) ? tr.data.find((n) => n.leaf === k) : null;
    document.getElementById('history-title').textContent = (node ? node.label : k) + ': history and nowcast';
    tw.fan(box, sr.data.filter((r) => r.leaf === k), node ? node.unit : (by[k] ? by[k].unit : ''), { height: 280 });
  }
  dash.onData(draw); window.addEventListener('tw-show', draw);
})();
