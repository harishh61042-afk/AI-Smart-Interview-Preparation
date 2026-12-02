// Dependency-free responsive smoke check using Chromium's DevTools Protocol.
// Start a disposable test-config SmartPrep server first, then run this script with its base URL.
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { createServer } from "node:net";
import { setTimeout as delay } from "node:timers/promises";

const baseUrl = (process.argv[2] || "http://127.0.0.1:5001").replace(/\/$/, "");
const outputDir = process.argv[3] || "docs/screenshots";
const edgePath = process.env.SMARTPREP_EDGE_PATH || [
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
].find((path) => existsSync(path));
if (!edgePath) throw new Error("Set SMARTPREP_EDGE_PATH to msedge.exe.");

const widths = [320, 360, 375, 390, 412, 414, 430, 600, 768, 820, 1024, 1280, 1366, 1440, 1920, 2560];
const viewports = [...widths.map((width) => ({ width, height: 900, mobile: width <= 600 })),
  { width: 844, height: 390, mobile: true, label: "landscape-844" }];
const pages = ["/", "/login", "/register", "/privacy", "/terms", "/cookies", "/help"];
const authenticatedPages = ["/dashboard", "/resume/upload", "/builder", "/skills/", "/interview/",
  "/career/", "/career/plan", "/career/portfolio", "/jobs/", "/history", "/profile"];
const errors = [];
const overflows = [];
const failures = [];
const performance = [];
const portServer = createServer();
await new Promise((resolve) => portServer.listen(0, "127.0.0.1", resolve));
const cdpPort = portServer.address().port;
await new Promise((resolve) => portServer.close(resolve));
const profile = `${process.env.TEMP || "."}\\smartprep-edge-smoke-${process.pid}`;
const edge = spawn(edgePath, ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
  "--remote-allow-origins=*", `--remote-debugging-port=${cdpPort}`, `--user-data-dir=${profile}`, "about:blank"],
{ windowsHide: true, stdio: "ignore" });

let target;
for (let i = 0; i < 50; i++) {
  try {
    const response = await fetch(`http://127.0.0.1:${cdpPort}/json/version`);
    if (response.ok) { target = await response.json(); break; }
  } catch { /* browser is still starting */ }
  await delay(200);
}
if (!target) { edge.kill(); throw new Error("Edge DevTools endpoint did not start."); }
const created = await fetch(`http://127.0.0.1:${cdpPort}/json/new?${encodeURIComponent(baseUrl + "/register")}`, { method: "PUT" });
if (!created.ok) { edge.kill(); throw new Error(`Could not create browser tab: HTTP ${created.status}`); }
const tab = await created.json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise((resolve, reject) => { ws.addEventListener("open", resolve, { once: true }); ws.addEventListener("error", reject, { once: true }); });

let nextId = 1;
const pending = new Map();
ws.addEventListener("message", (event) => {
  const message = JSON.parse(event.data);
  if (message.id && pending.has(message.id)) {
    const { resolve, reject } = pending.get(message.id); pending.delete(message.id);
    if (message.error) reject(new Error(message.error.message)); else resolve(message.result || {});
  } else if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails.text || "JavaScript exception");
  else if (message.method === "Log.entryAdded" && message.params.entry.level === "error") errors.push(message.params.entry.text);
  else if (message.method === "Network.responseReceived" && message.params.response.status >= 400)
    failures.push(`${message.params.response.status} ${message.params.response.url}`);
});
function cdp(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = nextId++; const timeout = setTimeout(() => { pending.delete(id); reject(new Error(`${method} timed out`)); }, 12000);
    pending.set(id, { resolve: (value) => { clearTimeout(timeout); resolve(value); }, reject });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const result = await cdp("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
  return result.result?.value;
}
async function navigate(path) {
  await cdp("Page.navigate", { url: baseUrl + path });
  for (let i = 0; i < 60; i++) {
    if (await evaluate("document.readyState === 'complete'")) return;
    await delay(100);
  }
  throw new Error(`Page did not finish loading: ${path}`);
}
async function inspectPage(path) {
  await cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await navigate(path);
  await delay(150);
  const timing = await evaluate(`(() => {const n=performance.getEntriesByType('navigation')[0];const paints=performance.getEntriesByType('paint');
    return {path:location.pathname,responseMs:Math.round(n.responseEnd-n.startTime),domReadyMs:Math.round(n.domContentLoadedEventEnd-n.startTime),
      fcpMs:Math.round(paints.find(x=>x.name==='first-contentful-paint')?.startTime||0),
      assetsBytes:performance.getEntriesByType('resource').reduce((s,x)=>s+(x.transferSize||0),0),vitals:window.__smartprepVitals};})()`);
  performance.push(timing);
  for (const viewport of viewports) {
    await cdp("Emulation.setDeviceMetricsOverride", { width: viewport.width, height: viewport.height,
      deviceScaleFactor: 1, mobile: viewport.mobile });
    const metric = await evaluate(`(() => {
      const root=document.documentElement, body=document.body;
      const duplicates=[...document.querySelectorAll('[id]')].map(e=>e.id).filter((id,i,a)=>a.indexOf(id)!==i);
      return {path:location.pathname,width:innerWidth,height:innerHeight,scrollWidth:Math.max(root.scrollWidth,body.scrollWidth),
        clientWidth:root.clientWidth,duplicates:[...new Set(duplicates)],title:document.title};
    })()`);
    if (metric.scrollWidth > metric.clientWidth + 1) overflows.push({ ...metric, viewport: viewport.label || viewport.width });
    if (metric.duplicates.length) errors.push(`${path} duplicate IDs: ${metric.duplicates.join(", ")}`);
    if (viewport.width === 390 && path === "/") {
      const image = await cdp("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
      writeFileSync(`${outputDir}/mobile-home-390.png`, Buffer.from(image.data, "base64"));
    }
    if (viewport.width === 390 && path === "/dashboard") {
      const image = await cdp("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
      writeFileSync(`${outputDir}/mobile-dashboard-390.png`, Buffer.from(image.data, "base64"));
    }
    if (viewport.width === 1366 && path === "/dashboard") {
      const image = await cdp("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
      writeFileSync(`${outputDir}/desktop-dashboard-1366.png`, Buffer.from(image.data, "base64"));
    }
  }
}

try {
  await cdp("Page.enable"); await cdp("Runtime.enable"); await cdp("Log.enable"); await cdp("Network.enable");
  await cdp("Page.addScriptToEvaluateOnNewDocument", { source: `window.__smartprepVitals={lcp:0,cls:0,events:[]};
    try{new PerformanceObserver(l=>l.getEntries().forEach(e=>window.__smartprepVitals.lcp=e.startTime)).observe({type:'largest-contentful-paint',buffered:true});}catch(e){}
    try{new PerformanceObserver(l=>l.getEntries().forEach(e=>{if(!e.hadRecentInput)window.__smartprepVitals.cls+=e.value;})).observe({type:'layout-shift',buffered:true});}catch(e){}
    try{new PerformanceObserver(l=>l.getEntries().forEach(e=>window.__smartprepVitals.events.push(e.duration))).observe({type:'event',buffered:true,durationThreshold:16});}catch(e){}` });
  mkdirSync(outputDir, { recursive: true });
  // Inspect public screens before creating a synthetic account in the isolated TestConfig database.
  mkdirSync(outputDir, { recursive: true });
  for (const path of pages) await inspectPage(path);
  await navigate("/");
  await cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  const homeImage = await cdp("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
  writeFileSync(`${outputDir}/mobile-home-390.png`, Buffer.from(homeImage.data, "base64"));

  // Create only a synthetic account in the isolated TestConfig database.
  await navigate("/register");
  await evaluate(`(() => {const f=document.querySelector('form');f.elements.name.value='Responsive Test';f.elements.email.value='responsive-${process.pid}@example.com';f.elements.password.value='Smartprep123';f.elements.confirm.value='Smartprep123';f.submit();return true;})()`);
  for (let i = 0; i < 50 && await evaluate("location.pathname === '/register'"); i++) await delay(100);
  if (await evaluate("location.pathname === '/register'")) {
    const detail = await evaluate("document.querySelector('main')?.innerText || 'no response details'");
    throw new Error(`Synthetic account registration failed: ${detail.slice(-800)}`);
  }

  // Capture and measure every requested width on authenticated module pages.
  for (const path of authenticatedPages) await inspectPage(path);

  // Verify the mobile menu opens, closes on Escape, and restores body scrolling.
  await navigate("/dashboard");
  await cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  const menuExists = await evaluate("!!document.querySelector('.menu-btn') && !!document.querySelector('#mobileNav')");
  if (menuExists) {
    const rect = await evaluate("(() => {const r=document.querySelector('.menu-btn').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};})()");
    await cdp("Input.dispatchMouseEvent", { type: "mousePressed", x: rect.x, y: rect.y, button: "left", clickCount: 1 });
    await cdp("Input.dispatchMouseEvent", { type: "mouseReleased", x: rect.x, y: rect.y, button: "left", clickCount: 1 }); await delay(350);
    const opened = await evaluate("document.querySelector('#mobileNav').classList.contains('show') && document.querySelector('.menu-btn').getAttribute('aria-expanded') === 'true'");
    await cdp("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
    await cdp("Input.dispatchKeyEvent", { type: "keyUp", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
    await delay(350);
    const closed = await evaluate("!document.querySelector('#mobileNav').classList.contains('show') && document.querySelector('.menu-btn').getAttribute('aria-expanded') === 'false' && document.body.style.overflow === ''");
    if (!opened || !closed) errors.push(`Mobile navigation check failed (opened=${opened}, closed-and-restored=${closed}).`);
  } else errors.push("Authenticated mobile navigation controls were not rendered.");

  const responseTimes = performance.map((entry) => entry.responseMs).sort((a, b) => a - b);
  const percentile = (values, p) => values.length ? values[Math.min(values.length - 1, Math.ceil(p * values.length) - 1)] : null;
  const browserVitals = await evaluate("window.__smartprepVitals");
  const fcpTimes = performance.map((entry) => entry.fcpMs).filter((value) => value > 0).sort((a, b) => a - b);
  const lcpTimes = performance.map((entry) => entry.vitals?.lcp || 0).filter((value) => value > 0).sort((a, b) => a - b);
  const clsValues = performance.map((entry) => entry.vitals?.cls || 0);
  const eventTimes = browserVitals.events || [];
  console.log(JSON.stringify({ pagesChecked: pages.length + authenticatedPages.length, viewportsPerPage: viewports.length,
    measurements: (pages.length + authenticatedPages.length) * viewports.length, horizontalOverflows: overflows,
    javascriptErrors: errors, httpFailures: failures,
    localBrowserPerformance: { conditions: "Edge headless; local loopback; empty in-memory SQLite test database; one sequential request per route; viewport starts at 390x844.",
      responseMsP50: percentile(responseTimes, .5), responseMsP95: percentile(responseTimes, .95),
      domReadyMsP95: percentile(performance.map((entry) => entry.domReadyMs).sort((a, b) => a - b), .95),
      fcpMsP50: percentile(fcpTimes, .5), fcpMsP95: percentile(fcpTimes, .95),
      lcpMsP50: percentile(lcpTimes, .5), lcpMsP95: percentile(lcpTimes, .95), maxInitialViewportCLS: Math.max(...clsValues),
      largestEventTimingMsOnNavigationMenuCheck: eventTimes.length ? Math.max(...eventTimes) : null,
      interactionMetricNote: "Synthetic browser menu input only; not a field INP measurement." },
    screenshots: [`${outputDir}/mobile-home-390.png`, `${outputDir}/mobile-dashboard-390.png`, `${outputDir}/desktop-dashboard-1366.png`] }, null, 2));
} finally {
  ws.close(); edge.kill();
}
