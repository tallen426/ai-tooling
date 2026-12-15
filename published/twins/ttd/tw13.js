
dash.calc('growth_lines', {
  inputs: ['series', 'tree', 'nowcast', 'history', 'history_items'],
  title: 'Growth by line item',
  description: 'QoQ, YoY, 2-yr stack (YoY + YoY a year earlier) and 3-yr stack for every dollar, count and per-unit line item; reported values where reported, else the twin median; n/m on a zero or negative base.',
  fn: (series, tree, nowcast, history, history_items) => twGrowth.lines({ series, tree, nowcast, history, history_items }),
});
dash.calc('growth_now', {
  inputs: ['growth_lines', 'nowcast'],
  title: 'Growth at the nowcast',
  description: 'The nowcast quarter of each nowcast metric with its growth rates, YoY range from the twin 80% range, and the latest reported YoY.',
  fn: (growth_lines, nowcast) => twGrowth.now(growth_lines, nowcast),
});
