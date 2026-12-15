/* Minimal read-only runtime for self-hosted twin dashboards.
   Implements the subset of the page API the twin pages use: dash.data / onData / calc / colors / setLink / params.
   Data come from window.__TW_DATA (data.js, a published snapshot). Page scripts are held back until the page markup is
   in place, then run in order, each in its own scope. */
(function () {
  const RAW = window.__TW_DATA || {};
  const calcs = {}, cache = {}, subs = [];
  let params = {};
  const rowsOf = (v) => {
    if (Array.isArray(v)) return {data: v, meta: null};
    if (v && typeof v === 'object') for (const k of ['rows', 'data', 'results']) if (Array.isArray(v[k])) return {data: v[k], meta: v.meta || null};
    return {data: v, meta: null};
  };
  const ok = (data, meta) => {
    const r = {status: 'ok', data, message: '', refreshing: false, truncated: false, meta};
    if (Array.isArray(data)) r.data.columns = data.length && typeof data[0] === 'object' && data[0] ? Object.keys(data[0]) : [];
    return r;
  };
  const dash = {
    colors: ['#2f6db5', '#d9822b', '#2a9d8f', '#8e5ea2', '#c0392b', '#6c7a89', '#b7950b', '#3d8b37', '#a35d6a', '#1f4e79'],
    data(id) {
      if (cache[id]) return cache[id];
      if (calcs[id]) {
        const c = calcs[id];
        const ins = (c.inputs || []).map((i) => dash.data(i));
        const bad = ins.find((x) => x.status !== 'ok');
        if (bad) return {status: bad.status, data: null, message: bad.message, refreshing: false, truncated: false, meta: null};
        try { return (cache[id] = ok(c.fn(...ins.map((x) => x.data)), null)); }
        catch (e) { console.error('calc', id, e); return {status: 'error', data: null, message: String(e), refreshing: false, truncated: false, meta: null}; }
      }
      if (!(id in RAW)) return {status: 'missing', data: [], message: 'Not in this snapshot', refreshing: false, truncated: false, meta: null};
      const {data, meta} = rowsOf(RAW[id]);
      return (cache[id] = ok(data, meta));
    },
    onData(fn) { subs.push(fn); try { fn(); } catch (e) { console.error(e); } },
    calc(id, spec) { calcs[id] = spec; delete cache[id]; },
    loader() {}, draw() {}, refresh() {},
    setLink(name) { try { history.replaceState(null, '', '#' + name); } catch (e) {} },
    params: () => ({...params}),
    setParams(p) { params = {...params, ...p}; Object.keys(calcs).forEach((k) => delete cache[k]); fire(); },
    resetParams() { params = {}; Object.keys(calcs).forEach((k) => delete cache[k]); fire(); },
  };
  function fire() { subs.forEach((fn) => { try { fn(); } catch (e) { console.error(e); } }); }
  window.dash = dash;
  window.claude = window.claude || {use: () => Promise.reject(new Error('Not available on the read-only copy'))};
  let t;
  window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(fire, 150); });
  // Page scripts (inline, and page files given as data-src) run in document order as ordinary global scripts, as they
  // would on the live page, once the markup is in place.
  document.addEventListener('DOMContentLoaded', async () => {
    for (const s of [...document.querySelectorAll('script[type="text/tw"]')]) {
      // Some live pages (DASH, CART) call tw.safeUrl without defining it; supply the same helper the other twins define.
      if (window.tw && !window.tw.safeUrl) window.tw.safeUrl = (u) => (/^https:\/\//.test(u || '') ? u : null);
      const el = document.createElement('script');
      try { el.textContent = s.dataset.src ? await (await fetch(s.dataset.src)).text() : s.textContent; }
      catch (e) { console.error('page script', s.dataset.src, e); continue; }
      s.replaceWith(el);
    }
    fire();
  });
})();
