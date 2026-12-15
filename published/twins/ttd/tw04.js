
(() => {
  // Narrative text lives in the `notes` dataset ({kind, title?, text, order?}); no figures are typed into the page.
  const kinds = {
    banner_main: 'banner-main', banner_sens: 'banner-sens', banner_market: 'banner-market', banner_scen: 'banner-scen',
  };
  const plain = { moved_note: 'moved-note', bt_intro: 'bt-intro', mk_grid_note: 'mk-grid-note', mk_rev_note: 'mk-rev-note' };
  function draw() {
    const n = dash.data('notes');
    if (n.status !== 'ok') return;
    const rows = n.data.slice().sort((a, b) => (a.order ?? 0) - (b.order ?? 0));
    const one = (k) => rows.find((r) => r.kind === k);
    Object.entries(kinds).forEach(([k, id]) => {
      const el = document.getElementById(id); const r = one(k); if (!el) return;
      el.replaceChildren(); el.hidden = !r; if (!r) return;
      if (r.title) { const b = document.createElement('b'); b.textContent = r.title + ' '; el.append(b); }
      el.append(r.text);
    });
    Object.entries(plain).forEach(([k, id]) => { const el = document.getElementById(id); const r = one(k); if (el && r) el.textContent = r.text; });
    const mt = one('moved_title'); if (mt) document.getElementById('moved-title').textContent = mt.text;
    const wk = document.getElementById('weak');
    wk.replaceChildren(...rows.filter((r) => r.kind === 'weak').map((r) => { const li = document.createElement('li'); li.textContent = r.text; return li; }));
  }
  dash.onData(draw);
})();
