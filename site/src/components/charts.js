import * as Plot from "npm:@observablehq/plot";

const INK = "#1b1e23", MUTED = "#8a8f98", BAND = "#c9d6ea", BAND_PRE = "#f1dfb8", MISS = "#b3261e";
const qlab = (q) => `Q${Math.ceil(+q.slice(5, 7) / 3)} ${q.slice(2, 4)}`;

// One small chart per metric: p10–p90 band, p50 tick, first-reported actual.
export function fanCharts(rows, {width}) {
  const metrics = [...new Set(rows.map((d) => d.metric))];
  const cols = width > 900 ? 2 : 1;
  const w = Math.floor((width - (cols - 1) * 16) / cols);
  const wrap = document.createElement("div");
  wrap.className = "fans";
  wrap.style.gridTemplateColumns = `repeat(${cols}, 1fr)`;
  for (const m of metrics) {
    const d = rows.filter((r) => r.metric === m).map((r) => ({...r, q: qlab(r.quarter)}));
    const domain = d.map((r) => r.q);
    const fig = Plot.plot({
      width: w, height: 190, marginLeft: 56, marginBottom: 28,
      title: `${m} (${d[0].unit})`,
      x: {domain, label: null, tickSize: 0},
      y: {grid: true, label: null, tickFormat: "~s", nice: true},
      marks: [
        Plot.ruleX(d, {x: "q", y1: "p10", y2: "p90", stroke: (r) => r.kind === "pre-registered" ? BAND_PRE : BAND, strokeWidth: 14}),
        Plot.tickY(d, {x: "q", y: "p50", stroke: INK, strokeWidth: 1.5}),
        Plot.dot(d.filter((r) => r.actual != null), {x: "q", y: "actual", r: 3.5, fill: (r) => r.in_80 ? INK : MISS, stroke: "white"}),
        Plot.tip(d, Plot.pointerX({x: "q", y: "p50",
          title: (r) => `${r.q} ${r.kind}\np10 ${r.p10.toLocaleString(undefined, {maximumFractionDigits: 2})}\np50 ${r.p50.toLocaleString(undefined, {maximumFractionDigits: 2})}\np90 ${r.p90.toLocaleString(undefined, {maximumFractionDigits: 2})}` +
            (r.actual != null ? `\nactual ${r.actual.toLocaleString(undefined, {maximumFractionDigits: 2})}${r.in_80 ? "" : " (outside band)"}` : "\nnot yet reported")}))
      ]
    });
    wrap.append(fig);
  }
  const key = document.createElement("p");
  key.className = "fn";
  key.innerHTML = `<span class="sw" style="background:${BAND}"></span> p10–p90 backtest &nbsp; <span class="sw" style="background:${BAND_PRE}"></span> p10–p90 pre-registered &nbsp; ● actual inside band &nbsp; <span style="color:${MISS}">●</span> actual outside band`;
  wrap.append(key);
  return wrap;
}

export function pitHist(rows, {width}) {
  return Plot.plot({
    width: Math.min(width, 720), height: 200, marginLeft: 40,
    x: {domain: [0, 1], label: "PIT (probability below the actual)"},
    y: {grid: true, label: "forecasts"},
    color: {legend: true, range: ["#4c6a92", "#a7b9d1", "#d39b3a"]},
    marks: [
      Plot.rectY(rows, Plot.binX({y: "count"}, {x: "pit", fill: "entity", thresholds: [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1]})),
      Plot.ruleY([0])
    ]
  });
}

export function pitStrip(rows, {width}) {
  return Plot.plot({
    width: Math.min(width, 720), height: 120, marginLeft: 150,
    x: {domain: [0, 1], label: "PIT (probability below the actual)", grid: true},
    y: {label: null},
    marks: [
      Plot.ruleX([0.1, 0.9], {stroke: MUTED, strokeDasharray: "3,3"}),
      Plot.dot(rows, {x: "pit", y: "set", fill: (d) => d.pit < 0.1 || d.pit > 0.9 ? MISS : INK, r: 4, fillOpacity: 0.8}),
      Plot.tip(rows, Plot.pointer({x: "pit", y: "set", title: (d) => `${d.entity} ${d.metric}\nPIT ${d.pit.toFixed(2)}`}))
    ]
  });
}

export function attribBars(rows, {width}) {
  const d = rows.map((r) => ({...r, q: qlab(r.quarter)}));
  const domain = [...new Set(d.map((r) => r.q))].sort((a, b) => (a.slice(3) + a[1]).localeCompare(b.slice(3) + b[1]));
  const err = [...new Map(d.map((r) => [r.q, {q: r.q, e: r.revenue_error}])).values()];
  return Plot.plot({
    width: Math.min(width, 900), height: 240, marginLeft: 56,
    x: {domain, label: null},
    y: {grid: true, label: "$mm, forecast − actual", tickFormat: "~s"},
    color: {legend: true, scheme: "tableau10"},
    marks: [
      Plot.barY(d, {x: "q", y: "contribution", fill: "driver"}),
      Plot.ruleY([0]),
      Plot.dot(err, {x: "q", y: "e", fill: INK, r: 3.5, stroke: "white", symbol: "diamond"}),
      Plot.tip(d, Plot.pointer(Plot.stackY({x: "q", y: "contribution", fill: "driver",
        title: (r) => `${r.q} ${r.driver}: ${Math.round(r.contribution).toLocaleString()}`})))
    ]
  });
}
