# Bug fix report

## Reproducible issues fixed

- The desktop navigation overflowed horizontally at a 1024 px viewport. The mobile navigation breakpoint now activates below 1200 px, where the full nav no longer fits.
- The dashboard loaded every ATS evaluation and completed interview to show only eight chart points. It now obtains exact counts and the same all-record average using aggregates, while loading only the most recent eight rows for charts/recent items. Null interview averages continue to count as zero, preserving the previous dashboard average behavior.
- Chart.js and its initializer were downloaded on every route. They now load only on pages that render charts; an empty dashboard does not download them.
- Mobile navigation's accessible label/state was not tied to the Bootstrap offcanvas lifecycle. The menu now tracks expanded/collapsed state and closes when a link is selected.
- Narrow-screen controls and fixed elements lacked safe-area allowances and touch sizing. Safe-area padding, responsive dialog bounds, wrapping, and coarse-pointer targets were added.
- Two identical Adzuna configuration blocks were present; the duplicate was removed.
- Resume preview blocks can contain long unbroken links/text; previews now wrap content instead of widening the document.
- Flask 3.0.3 does not enforce its later `TRUSTED_HOSTS` setting. LAN mode now sets an explicit host allowlist, and an application request guard rejects other Host headers with a styled 400 response.

The ATS and interview score formulas were not changed. Database tables/records were not reset or rewritten.

## Verification and known limits

The existing pytest suite passes after these changes (one OCR integration test is skipped when the Tesseract executable is unavailable). The browser sweep reported no JavaScript errors, duplicate IDs, HTTP failures or horizontal overflow. See [responsive results](RESPONSIVE_TEST_REPORT.md) and [performance measurements](PERFORMANCE_REPORT.md).

No coding runner or campus placement admin feature is present to audit as a working module. Live third-party Adzuna/GitHub/AI behavior was not exercised with external credentials. Audio capture was not tested on a real phone. No physical device or alternate browser engine was available.
