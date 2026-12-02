# Responsive test report

## Browser and method

- Browser engine: Microsoft Edge (Chromium), headless on Windows.
- Harness: `scripts/responsive_smoke.mjs`, using the browser's DevTools Protocol without adding a runtime dependency.
- Data safety: a separate `TestConfig` Flask app backed by an empty in-memory SQLite database; one synthetic account was registered. The configured MySQL database was not used for the viewport suite.
- Screens checked: home, login, registration, privacy, terms, cookies, help, dashboard, resume upload, resume builder, skills, interview setup, career recommendations, preparation planner, portfolio review, job search, history and profile.
- Viewports per screen: 320, 360, 375, 390, 412, 414, 430, 600, 768, 820, 1024, 1280, 1366, 1440, 1920 and 2560 px wide, plus 844 × 390 landscape. Total: 306 measurements.

## Results after fixes

- Horizontal overflow: none across the 306 screen/viewport pairs.
- Browser JavaScript exceptions: none observed.
- HTTP asset/page failures: none observed.
- Duplicate rendered HTML IDs: none observed.
- Mobile navigation: opened by touch input, Escape closed it, `aria-expanded` tracked state, and body scrolling was restored.
- Touch sizing: coarse-pointer buttons, navigation links, inputs, and common controls receive 44 px targets (48 px form controls).

## Screenshots

- [Mobile home at 390 px](screenshots/mobile-home-390.png)
- [Mobile dashboard at 390 px](screenshots/mobile-dashboard-390.png)
- [Desktop dashboard at 1366 px](screenshots/desktop-dashboard-1366.png)

This is a browser-viewport simulation, not testing on a physical phone. Only Edge/Chromium was available for automated browser checks; Chrome, Firefox, Safari, Android Chrome, iPhone Safari and Samsung Internet were not separately verified. Authenticated reports with populated real-looking records were not used; the test account's database was empty. The local Wi-Fi URL was verified from the laptop, but no physical phone was available to confirm client-to-client Wi-Fi routing.

To rerun without touching MySQL, start this isolated server in one PowerShell window from `backend`:

```powershell
..\..\.venv\Scripts\python.exe -c "from app import create_app; from config import TestConfig; from app.extensions import db; from werkzeug.serving import make_server; app=create_app(TestConfig); ctx=app.app_context(); ctx.push(); db.create_all(); make_server('127.0.0.1',5001,app).serve_forever()"
```

Then in a second PowerShell window from the project root run `node scripts/responsive_smoke.mjs http://127.0.0.1:5001 docs/screenshots`. Stop the preview server with Ctrl+C.
