# Performance report

## Measured local browser run

Measured with `scripts/responsive_smoke.mjs` in Edge headless on this Windows laptop. The app was a separate `TestConfig` process using an empty in-memory SQLite database, on loopback, with one request per route and viewport initially set to 390 × 844. Results cover 18 public and authenticated route screens; this is a small functional sample, not a load test or production/MySQL benchmark.

| Metric | Observed |
| --- | ---: |
| Flask response time p50 | 16 ms |
| Flask response time p95 | 29 ms |
| DOM ready p95 | 140 ms |
| First Contentful Paint p50 / p95 | 76 ms / 156 ms |
| Largest Contentful Paint p50 / p95 | 76 ms / 156 ms |
| Initial viewport cumulative layout shift, maximum | 0.00 |
| Largest Event Timing entry during synthetic menu check | 40 ms |

The Event Timing sample is not a field INP measurement. The simulated browser run does not establish real mobile network performance or production p95. It does not include external API, OCR, AI, upload, or PDF-export workloads.

The first browser sweep, before the navigation breakpoint fix, found horizontal overflow at 1024 px and measured 70 ms response p95. The final run reported 29 ms, but warm-cache/run variance means this is not treated as a controlled speedup comparison; no claim is made that response time improved by a fixed percentage.

The actual MySQL-backed Wi-Fi instance was separately checked with one request per route from the laptop: `/` 99 ms, `/login` 24 ms, `/register` 16 ms, `/privacy` 32 ms, CSS 67 ms and `main.js` 18 ms. MySQL `SELECT 1` returned `1`; these individual samples are not percentiles or a benchmark. An unauthenticated `/dashboard` correctly returned a 302 redirect to login.

## Changes

- Dashboard summary charts now fetch only their latest eight data points and use database aggregates for all-record counts and averages.
- Chart.js and its app initializer are conditional; common pages without charts do not download the chart library.
- Static asset cache lifetime is zero in development and one hour when `SMARTPREP_ENV=production`. Versioned Bootstrap/Chart.js assets are locally served.
- Adzuna/GitHub calls retain bounded timeouts and response sizes. Resume parsing and document export remain synchronous; OCR/upload and export concurrency should be load-tested before larger deployments.
