/* What-if engine for twin dashboards (2026-11-30). Pure functions, no DOM; used by the What-if tab and by the Node test.
   Input: the whatif.json written by twin/export_whatif.py. Overrides change a node's path; identities and accumulations
   downstream are recomputed in the simulator's order, per draw. Behavioural rules are NOT re-simulated (held at their draws).
   No eval / new Function: expressions are parsed by a small recursive-descent parser into closures. */
(function (root) {
  "use strict";

  function decode(b64, n) {
    var bin = typeof atob === "function" ? atob(b64) : Buffer.from(b64, "base64").toString("binary");
    var buf = new ArrayBuffer(bin.length), u8 = new Uint8Array(buf);
    for (var i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    var f32 = new Float32Array(buf), out = new Float64Array(f32.length);
    for (var j = 0; j < f32.length; j++) out[j] = f32[j];
    return out;
  }

  // ---- expression parser: numbers, names (letters, digits, _ . :), + - * / **, unary -, parentheses, log(), exp()
  function tokenize(s) {
    var t = [], i = 0, m;
    var re = /\s*(?:(\d+\.?\d*(?:[eE][-+]?\d+)?)|([A-Za-z_][A-Za-z0-9_.:]*)|(\*\*|[-+*/()]))/y;
    while (i < s.length) {
      re.lastIndex = i;
      m = re.exec(s);
      if (!m) { if (/^\s*$/.test(s.slice(i))) break; throw new Error("bad token at " + s.slice(i)); }
      if (m[1] !== undefined) t.push({ k: "n", v: parseFloat(m[1]) });
      else if (m[2] !== undefined) t.push({ k: "id", v: m[2] });
      else t.push({ k: "op", v: m[3] });
      i = re.lastIndex;
    }
    return t;
  }

  function parse(text, resolve) {
    var t = tokenize(text), p = 0;
    function peek(v) { return p < t.length && t[p].k === "op" && t[p].v === v; }
    function expr() { var a = term(); while (peek("+") || peek("-")) { var o = t[p++].v, b = term(), x = a; a = o === "+" ? bin(x, b, function (u, w) { return u + w; }) : bin(x, b, function (u, w) { return u - w; }); } return a; }
    function term() { var a = unary(); while (peek("*") || peek("/")) { var o = t[p++].v, b = unary(), x = a; a = o === "*" ? bin(x, b, function (u, w) { return u * w; }) : bin(x, b, function (u, w) { return u / w; }); } return a; }
    function unary() { if (peek("-")) { p++; var a = unary(); return function (d, q) { return -a(d, q); }; } if (peek("+")) { p++; return unary(); } return power(); }
    function power() { var a = atom(); if (peek("**")) { p++; var b = unary(), x = a; return function (d, q) { return Math.pow(x(d, q), b(d, q)); }; } return a; }
    function bin(a, b, f) { return function (d, q) { return f(a(d, q), b(d, q)); }; }
    function atom() {
      var k = t[p];
      if (!k) throw new Error("unexpected end: " + text);
      if (k.k === "n") { p++; var c = k.v; return function () { return c; }; }
      if (k.k === "op" && k.v === "(") { p++; var a = expr(); if (!peek(")")) throw new Error("missing ) in " + text); p++; return a; }
      if (k.k === "id") {
        p++;
        if (peek("(")) {
          p++; var arg = expr(); if (!peek(")")) throw new Error("missing ) in " + text); p++;
          if (k.v === "log") return function (d, q) { return Math.log(arg(d, q)); };
          if (k.v === "exp") return function (d, q) { return Math.exp(arg(d, q)); };
          throw new Error("function not allowed: " + k.v);
        }
        var get = resolve(k.v);
        return get;
      }
      throw new Error("unexpected token in " + text);
    }
    var f = expr();
    if (p !== t.length) throw new Error("trailing tokens in " + text);
    return f;
  }

  function Model(spec) {
    var Q = spec.quarters.length, D = spec.draws, self = this;
    this.spec = spec; this.Q = Q; this.D = D; this.q0 = spec.first_forecast;
    this.base = {}; this.kind = {};
    Object.keys(spec.nodes).forEach(function (n) {
      var a = decode(spec.nodes[n].b64), w = a.length / D;
      if (w < Q) { var b = new Float64Array(D * Q).fill(NaN); for (var d = 0; d < D; d++) for (var q = 0; q < w; q++) b[d * Q + q] = a[d * w + q]; a = b; }   // identity: reported quarters only
      self.base[n] = a; self.kind[n] = spec.nodes[n].kind;
    });
    this.edges = spec.edges.map(function (e) {
      var ent = e.target.split(":")[0];
      var full = function (name) { return name.indexOf(":") >= 0 ? name : ent + ":" + name; };
      var rec = { target: e.target, type: e.type, refs: e.refs, window: e.window || null, driver: e.driver || null, rule: e.rule || null };
      rec.eta = e.eta ? decode(e.eta) : null;
      rec.compile = function (vals) {
        return parse(e.expr, function (name) { var a = vals[full(name)]; if (!a) throw new Error("unknown node " + name); return function (d, q) { return a[d * Q + q]; }; });
      };
      return rec;
    });
    this.followTargets = {};
    this.edges.forEach(function (e) { if (e.type === "follow") self.followTargets[e.target] = true; });
    this.base0 = this.base;
    this.base = this.run([]);           // identity targets: recomputed from the drivers in the simulator's order
    this.base0 = this.base;             // follow edges scale against the full base (drivers and identities)
  }

  /* overrides: [{node, mode: "pct"|"level"|"growth_yoy", value, from: quarterIndex, to: quarterIndex}] (indexes into spec.quarters)
     pct: multiply the drawn path by (1 + value); level: set to value; growth_yoy: path(q) = path(q-4) * (1 + value) */
  Model.prototype.run = function (overrides) {
    var Q = this.Q, D = this.D, q0 = this.q0, v = {}, self = this, dirty = {};
    Object.keys(this.base).forEach(function (n) { v[n] = self.base[n]; });
    var post = {};
    (overrides || []).forEach(function (o) {
      if (o.mode === "pct" && self.followTargets[o.node]) { post[o.node] = o; dirty[o.node] = true; return; }   // a rule-governed line: scale after its rule replays
      var a = new Float64Array(v[o.node]), from = Math.max(o.from == null ? q0 : o.from, q0), to = o.to == null ? Q - 1 : o.to;
      for (var d = 0; d < D; d++) for (var q = from; q <= to; q++) {
        var i = d * Q + q;
        if (o.mode === "pct") a[i] = a[i] * (1 + o.value);
        else if (o.mode === "level") a[i] = o.value;
        else if (o.mode === "growth_yoy") a[i] = a[i - 4] * (1 + o.value);
      }
      v[o.node] = a; dirty[o.node] = true;
    });
    var any = Object.keys(dirty).length > 0;
    this.edges.forEach(function (e) {
      if (any && !e.refs.some(function (r) { return dirty[r]; }) && !dirty[e.target]) return;   // untouched: keep the drawn values
      var out = new Float64Array(v[e.target]);
      if (e.type === "follow" && !any) return;   // base run: rule-governed lines keep their drawn paths
      if (e.type === "follow") {           // first-order emulation of a follow rule: scale with the driver
        // replay of the rule on the difference from the drawn path (see twin/export_whatif.py)
        var bt = self.base0[e.target], dv = v[e.driver], db = self.base0[e.driver], ru = e.rule;
        for (var dd = 0; dd < D; dd++) {
          var o = dd * Q, ld = function (k) { return Math.log(dv[o + k] / db[o + k]); };
          for (var qq = q0; qq < Q; qq++) {
            var prev = Math.log(out[o + qq - 1] / bt[o + qq - 1]);
            var sn = 0, sb = 0; for (var k = qq - 3; k <= qq; k++) { sn += dv[o + k]; sb += db[o + k]; }
            var d4 = Math.log(sn / sb), dc;
            if (ru.kind === "follow_driver") dc = prev + (1 - ru.w[qq]) * ru.beta * (ld(qq) - ld(qq - 4)) / 4 + ru.pull[qq] * ru.lam_lr * (d4 - prev);
            else dc = prev + (1 - ru.w[qq]) * ru.lam * (d4 - prev);
            out[o + qq] = bt[o + qq] * Math.exp(dc);
          }
        }
        var po = post[e.target];
        if (po) for (var d2 = 0; d2 < D; d2++) for (var q2 = Math.max(po.from == null ? q0 : po.from, q0); q2 < Q; q2++) out[d2 * Q + q2] *= 1 + po.value;
        v[e.target] = out; dirty[e.target] = true; return;
      }
      var f = e.compile(v);
      for (var q = q0; q < Q; q++) {
        if (e.window && !e.window[q]) continue;
        for (var d = 0; d < D; d++) {
          var i = d * Q + q, val = f(d, q);
          out[i] = e.type === "accumulate" ? out[i - 1] + val + e.eta[i] : val;
        }
      }
      v[e.target] = out; dirty[e.target] = true;
    });
    return v;
  };

  /* value per share, as twin/market_valuation.value_per_share (FCF - SBC discounted quarterly after v0, terminal on trailing-4Q op income) */
  Model.prototype.valuePerShare = function (v, k) {
    var s = this.spec, ent = s.entity, Q = this.Q, D = this.D, v0 = s.valuation.v0, kk = Object.assign({}, s.valuation.defaults, k || {});
    var sv = s.valuation, fcf = v[ent + ":" + (sv.fcf_node || "fcf")], sbc = v[ent + ":" + (sv.sbc_node || "sbc")], oi = v[ent + ":op_income"], nc = v[ent + ":net_cash"], sh = v[ent + ":shares_diluted"];
    var ncC = sv.net_cash_const, shC = sv.shares_const;     // DASH: balance sheet not in the graph, Q3 26 values held constant
    var out = new Float64Array(D), H = Q - (v0 + 1);
    for (var d = 0; d < D; d++) {
      var pv = 0, df = 1;
      for (var h = 0; h < H; h++) { df = Math.pow(1 + kk.wacc, -(h + 1) / 4); pv += (fcf[d * Q + v0 + 1 + h] - sbc[d * Q + v0 + 1 + h]) * df; }
      var ltm = 0; for (var j = Q - 4; j < Q; j++) ltm += oi[d * Q + j];
      var nopat = Math.max(ltm, 0) * (1 - kk.tax), tv = nopat * (1 + kk.g) * (1 - kk.g / kk.roic) / (kk.wacc - kk.g);
      out[d] = ((ncC != null ? ncC : nc[d * Q + v0]) + pv + tv * df) / (shC != null ? shC : sh[d * Q + v0]) + (kk.shield_ps || 0);
    }
    return out;
  };

  function quantile(arr, p) { var a = Array.prototype.slice.call(arr).filter(function (x) { return isFinite(x); }).sort(function (x, y) { return x - y; }); if (!a.length) return NaN; var h = (a.length - 1) * p, l = Math.floor(h); return a[l] + (a[Math.min(l + 1, a.length - 1)] - a[l]) * (h - l); }
  function fySum(model, arr, year) { var Q = model.Q, D = model.D, idx = [], out = new Float64Array(D); model.spec.quarters.forEach(function (q, i) { if (q.slice(0, 4) === String(year)) idx.push(i); }); if (idx.length !== 4) return null; for (var d = 0; d < D; d++) { var s = 0; idx.forEach(function (i) { s += arr[d * Q + i]; }); out[d] = s; } return out; }
  function column(model, arr, qi) { var out = new Float64Array(model.D); for (var d = 0; d < model.D; d++) out[d] = arr[d * model.Q + qi]; return out; }

  var api = { Model: Model, parse: parse, decode: decode, quantile: quantile, fySum: fySum, column: column };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.TwinWhatIf = api;
})(typeof window !== "undefined" ? window : this);
