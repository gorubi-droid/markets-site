/* Stand-in for the Claude Data viewer's `dash` API, for the static site.
   Datasets are the CSV files in ./data, listed in window.DASH_SITE.files. */
(function () {
  const SITE = window.DASH_SITE || { files: {}, build: '' };
  const store = {};      // dataset id -> {status, data, message}
  const calcs = {};      // calc id -> {inputs, fn}
  const loaders = {};
  const draws = new Map();   // name -> {fn} | {mount, update, unmount}
  const onDatas = [];
  let calcCache = {};
  let params = {};
  let started = false;
  let queued = false;

  function parse(text) {
    text = text.replace(/^\ufeff/, '');
    const first = text.split(/\r?\n/, 1)[0] || '';
    const count = (c) => first.split(c).length;
    const delim = [',', ';', '\t'].sort((a, b) => count(b) - count(a))[0];
    return d3.dsvFormat(delim).parse(text.replace(/\r\n/g, '\n'), (r) => {
      for (const k in r) if (r[k] === '') r[k] = null;
      return r;
    });
  }

  function load(id) {
    store[id] = { status: 'loading', data: [], message: '' };
    fetch('data/' + SITE.files[id] + '?v=' + SITE.build)
      .then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); })
      .then((t) => { store[id] = { status: 'ok', data: parse(t), message: '' }; schedule(); })
      .catch((e) => { store[id] = { status: 'error', data: [], message: String(e.message || e) }; schedule(); });
  }

  function result(status, data, message) {
    return { status, data, message: message || '', refreshing: false, truncated: false, meta: null,
             columns: data && data.columns ? data.columns : [] };
  }

  function data(id) {
    if (calcs[id]) {
      if (calcCache[id]) return calcCache[id];
      const c = calcs[id];
      const ins = (c.inputs || []).map((i) => data(i));
      const bad = ins.find((r) => r.status !== 'ok');
      let res;
      if (bad) res = result(bad.status === 'missing' ? 'error' : bad.status, null, bad.message);
      else {
        try { res = result('ok', c.fn(...ins.map((r) => r.data))); }
        catch (e) { console.error('calc ' + id, e); res = result('error', null, String(e.message || e)); }
      }
      calcCache[id] = res;
      return res;
    }
    if (!(id in SITE.files)) return result('missing', []);
    if (!store[id]) load(id);
    const s = store[id];
    return result(s.status, s.data, s.message);
  }

  function runDraw(name, el) {
    const d = draws.get(name);
    if (!d) return;
    try {
      if (d.fn) d.fn(el);
      else {
        if (!el.__dashMounted) { el.replaceChildren(); el.__dashMade = d.mount ? d.mount(el) : undefined; el.__dashMounted = true; }
        if (d.update) d.update(el, el.__dashMade);
      }
      el.classList.remove('dash-skeleton');
    } catch (e) {
      console.error('draw ' + name, e);
      if (!d.fn) { try { d.unmount && d.unmount(el, el.__dashMade); } catch (_) {} el.__dashMounted = false; }
    }
  }

  function visible(el) {
    if (el.closest('[hidden]')) return false;
    const p = el.parentElement && el.parentElement.closest('[data-draw]');
    return !p;
  }

  function drawAll(only) {
    for (const name of draws.keys()) {
      if (only && name !== only) continue;
      document.querySelectorAll('[data-draw="' + CSS.escape(name) + '"]').forEach((el) => {
        if (visible(el)) runDraw(name, el);
      });
    }
  }

  function render() {
    queued = false;
    calcCache = {};
    for (const f of onDatas) { try { f(); } catch (e) { console.error('onData', e); } }
    drawAll();
  }

  function schedule() {
    if (!started || queued) return;
    queued = true;
    setTimeout(render, 16);
  }

  const dash = {
    data,
    calc(id, spec) { calcs[id] = { inputs: spec.inputs || [], fn: spec.fn }; },
    loader(id, spec) { loaders[id] = spec; },
    draw(name, spec) {
      if (spec === undefined) { calcCache = {}; drawAll(name); return; }
      draws.set(name, typeof spec === 'function' ? { fn: spec } : spec);
    },
    onData(fn) { onDatas.push(fn); if (started) { try { fn(); } catch (e) { console.error(e); } } },
    colors: ['#2c6db5', '#d9822b', '#3a9a6b', '#a5506b', '#7a5fb0', '#8a7a2e', '#4a9bb5', '#b55a3a'],
    refresh() {},
    params() { return { ...params }; },
    setParams(o) { for (const k in o) { if (o[k] == null) delete params[k]; else params[k] = o[k]; } schedule(); },
    resetParams() { params = {}; schedule(); },
    setLink(name) { try { history.replaceState(null, '', '#' + name); } catch (_) {} },
    __start() {
      started = true;
      render();
      let w = window.innerWidth;
      window.addEventListener('resize', () => { if (window.innerWidth !== w) { w = window.innerWidth; schedule(); } });
      new MutationObserver((ms) => { if (ms.some((m) => m.attributeName === 'hidden' || m.attributeName === 'open')) schedule(); })
        .observe(document.getElementById('dash-root') || document.body, { attributes: true, subtree: true, attributeFilter: ['hidden', 'open'] });
    },
  };
  window.dash = dash;
})();
