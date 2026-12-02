/* Chart.js helpers. Any <canvas data-chart='{"type":"line", ...}'> is rendered with the app palette.
   Data comes from the server as JSON (real database values only). */
(function () {
  "use strict";
  if (!window.Chart) { return; }
  var YELLOW = "#f5c518", DARK = "#1c1d21", GREY = "#c9ccd6", SOFT = "rgba(255,216,74,.35)";
  Chart.defaults.font.family = "system-ui, -apple-system, Segoe UI, sans-serif";
  var charts = [];
  function applyTheme() {
    var dark = document.documentElement.dataset.theme === "dark";
    var foreground = dark ? "#d0d2d8" : "#5b5f6b";
    var grid = dark ? "rgba(255,255,255,.12)" : "rgba(0,0,0,.06)";
    Chart.defaults.color = foreground;
    charts.forEach(function (chart) {
      chart.options.color = foreground;
      if (chart.options.scales) {
        Object.keys(chart.options.scales).forEach(function (key) {
          var scale = chart.options.scales[key];
          if (scale.ticks) { scale.ticks.color = foreground; }
          if (scale.grid) { scale.grid.color = grid; }
          if (scale.angleLines) { scale.angleLines.color = grid; }
        });
      }
      chart.update("none");
    });
  }
  window.addEventListener("smartprep:themechange", applyTheme);

  function build(canvas) {
    var cfg;
    try { cfg = JSON.parse(canvas.getAttribute("data-chart")); } catch (e) { return; }
    var type = cfg.type, labels = cfg.labels || [], values = cfg.values || [];
    if (type !== "compare" && !values.length) { return; }
    var common = { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } };
    var config;
    if (type === "line") {
      config = { type: "line", data: { labels: labels, datasets: [{ data: values, borderColor: DARK, backgroundColor: SOFT, pointBackgroundColor: YELLOW,
        pointBorderColor: DARK, pointRadius: 5, fill: true, tension: .35, borderWidth: 2.5 }] },
        options: Object.assign({}, common, { scales: { y: { min: 0, max: cfg.max || 100, grid: { color: "rgba(0,0,0,.06)" } }, x: { grid: { display: false } } } }) };
    } else if (type === "bar") {
      config = { type: "bar", data: { labels: labels, datasets: [{ data: values, backgroundColor: values.map(function (v) { return v >= (cfg.good || 7) ? YELLOW : (v >= (cfg.ok || 5) ? "#ffe680" : GREY); }),
        borderRadius: 10, borderSkipped: false, maxBarThickness: 46 }] },
        options: Object.assign({}, common, { scales: { y: { min: 0, max: cfg.max || 10, grid: { color: "rgba(0,0,0,.06)" } }, x: { grid: { display: false } } } }) };
    } else if (type === "radar") {
      config = { type: "radar", data: { labels: labels, datasets: [{ data: values, backgroundColor: SOFT, borderColor: DARK, pointBackgroundColor: YELLOW, pointBorderColor: DARK, borderWidth: 2 }] },
        options: Object.assign({}, common, { scales: { r: { min: 0, max: cfg.max || 10, ticks: { stepSize: 2, backdropColor: "transparent" }, grid: { color: "rgba(0,0,0,.08)" }, angleLines: { color: "rgba(0,0,0,.08)" } } } }) };
    } else if (type === "compare") {
      config = { type: "bar", data: { labels: labels, datasets: cfg.datasets.map(function (d, i) { return { label: d.label, data: d.values, backgroundColor: i === 0 ? GREY : YELLOW, borderRadius: 8 }; }) },
        options: Object.assign({}, common, { plugins: { legend: { display: true } }, scales: { y: { min: 0, max: 100, grid: { color: "rgba(0,0,0,.06)" } }, x: { grid: { display: false } } } }) };
    } else if (type === "doughnut") {
      config = { type: "doughnut", data: { labels: labels, datasets: [{ data: values, backgroundColor: cfg.colors || [YELLOW, "#ff8f80", "#9fb0f0"], borderColor: "#fff", borderWidth: 3 }] },
        options: { responsive: true, maintainAspectRatio: false, cutout: "68%", plugins: { legend: { display: true, position: "bottom" } } } };
    } else { return; }
    charts.push(new Chart(canvas, config));
  }
  document.querySelectorAll("canvas[data-chart]").forEach(build);
  applyTheme();
})();
