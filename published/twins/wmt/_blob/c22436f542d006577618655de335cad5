
(() => {
  let sortKey = 'quarter', asc = false;
  document.querySelectorAll('#ev-table .tw-th').forEach((b) => b.addEventListener('click', () => { const k = b.dataset.sort; asc = sortKey === k ? !asc : k !== 'quarter'; sortKey = k; draw(); }));
  document.getElementById('ev-search').addEventListener('input', () => draw());
  function draw() {
    if (window.twActive !== 'evidence') return;
    const ev = dash.data('evidence'); const dis = document.getElementById('disagree'); const tb = document.querySelector('#ev-table tbody');
    if (ev.status === 'error') { tw.fail(dis); return; }
    if (!tw.ready(ev)) return;
    const off = ev.data.filter((r) => Math.abs(r.z) > 1).sort((a, b) => Math.abs(b.z) - Math.abs(a.z));
    dis.replaceChildren(...(off.length ? off : [null]).map((r) => {
      const li = document.createElement('li');
      if (!r) { li.className = 'tw-empty'; li.textContent = 'Every reading sits within one standard error of the model.'; return li; }
      const h = document.createElement('div'); const b = document.createElement('b'); b.textContent = r.label; h.append(b, ' · ' + r.period + ' · reading ' + tw.f(r.unit, r.evidence) + ', model ');
      const p = document.createElement('span'); p.className = 'warn'; p.textContent = tw.f(r.unit, r.model_p50); p.dataset.source = 'evidence'; p.dataset.field = 'model_p50'; p.dataset.where = 'id=' + encodeURIComponent(r.id); h.append(p, ' (' + d3.format('+.1f')(r.z) + ' standard errors)');
      li.append(h); return li;
    }));
    const qy = document.getElementById('ev-search').value.trim().toLowerCase();
    const rows = ev.data.filter((r) => !qy || (r.label + ' ' + r.period + ' ' + r.notes + ' ' + tw.host(r.source)).toLowerCase().includes(qy))
      .sort((a, b) => { const x = a[sortKey], y = b[sortKey]; const c = typeof x === 'number' ? x - y : String(x).localeCompare(String(y)); return asc ? c : -c; });
    document.querySelectorAll('#ev-table th').forEach((th) => { const b = th.querySelector('.tw-th'); th.setAttribute('aria-sort', b && b.dataset.sort === sortKey ? (asc ? 'ascending' : 'descending') : 'none'); });
    tb.replaceChildren(...rows.map((r) => {
      const tr = document.createElement('tr'); tr.dataset.key = r.id;
      const td = (txt, cls) => { const c = document.createElement('td'); if (cls) c.className = cls; c.textContent = txt; tr.append(c); return c; };
      td(r.period); td(r.label);
      td(tw.f(r.unit, r.evidence) + (r.evidence_sd ? ' ± ' + tw.f(r.unit, r.evidence_sd) : ''), 'num');
      td(tw.f(r.unit, r.model_p50) + ' (' + tw.f(r.unit, r.model_p10) + ' – ' + tw.f(r.unit, r.model_p90) + ')', 'num');
      const c = document.createElement('td'); const bar = document.createElement('div'); bar.className = 'tw-zbar';
      const mid = document.createElement('u'); const mk = document.createElement('i'); const zc = Math.max(-3, Math.min(3, r.z || 0));
      mk.style.left = 'calc(' + ((zc + 3) / 6 * 100) + '% - 1.5px)'; if (Math.abs(r.z) > 1) mk.style.background = 'var(--color-warn)'; bar.append(mid, mk);
      const lab = document.createElement('div'); lab.textContent = d3.format('+.1f')(r.z); c.append(lab, bar); tr.append(c);
      const sc = document.createElement('td'); const u = tw.safeUrl(r.source);
      if (u) { const a = document.createElement('a'); a.href = u; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'tw-link'; a.textContent = tw.host(u); sc.append(a, ' · ' + d3.utcFormat('%b %-d, %Y')(new Date(r.known_at))); } else sc.textContent = 'n/a';
      tr.append(sc); td(r.notes);
      return tr;
    }));
  }
  dash.onData(draw); window.addEventListener('tw-show', draw);
})();
