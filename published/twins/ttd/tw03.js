
(() => {
  const tabs = [...document.querySelectorAll('.tw-tab')];
  const show = (id) => {
    tabs.forEach((t) => t.setAttribute('aria-selected', String(t.dataset.page === id)));
    document.querySelectorAll('.tw-page').forEach((p) => { p.hidden = p.id !== id; });
    dash.setLink(id); window.twActive = id; window.dispatchEvent(new Event('tw-show'));
  };
  tabs.forEach((t) => t.addEventListener('click', () => show(t.dataset.page)));
  const named = location.hash.slice(1);
  window.twActive = 'nowcast';
  if (tabs.some((t) => t.dataset.page === named)) show(named);
})();
