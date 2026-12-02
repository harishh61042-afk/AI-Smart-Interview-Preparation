# SmartPrep Upgrade Report

Date: 30 November 2026

## Audit summary

The active application is `smartprep/`: Flask blueprints, SQLAlchemy models, MySQL configuration, Jinja templates and static assets. The workspace also contains a nested older project copy; it was not changed. The active project has its own Git repository and was already on branch `upgrade/production-readiness`; the workspace root itself is not a repository. The project working tree contained other modified files outside this change, which were left untouched. No files were deleted. The README and existing tests document the integrated resume, ATS, skill-gap, interview, career and history workflow.

Existing security and workflow protections include hashed passwords, login-required module routes, user-owned record lookups, CSRF protection, upload validation, request limits, external-AI session consent, and explicit confirmation for destructive POST actions. ATS and interview scoring code and database schema were not modified.

## Feature classification

| Feature | Result |
| --- | --- |
| Dark mode, global page search, skip link, back to top, print styles | Implemented in shared shell |
| Mobile navigation, upload feedback, loading overlay, copy helper, destructive confirmation | Already available; shared behavior retained and copy failure feedback improved |
| Privacy, terms, cookie policy, FAQ | Implemented as public pages, with owner-review caveat |
| Optional cookie consent | Not applicable: code uses essential session/CSRF cookies only; no non-essential trackers found |
| Refunds, subscriptions, marketing unsubscribe, UTM analytics, support button | Not applicable: no payment, marketing email, analytics requirement or verified support channel found |
| Database changes/migrations | None required |
| Domain and public deployment | Not performed; external configuration remains with operator |

## Changes

- Added public `/privacy`, `/terms`, `/cookies` and `/help` pages. Privacy wording reflects local processing, opt-in configured AI, redaction behavior, browser speech recognition, cookie usage, and resume/account deletion behavior found in the code and README.
- Added privacy notices at registration, resume upload and immediately beside browser speech input.
- Added page search with only navigation destinations rendered for the current authentication state. It does not query private records.
- Added system-preference dark mode with a saved local preference and a pre-style head script to reduce theme flash.
- Added a skip link, scroll-triggered back-to-top control, shared footer navigation and print rules.
- Served the existing vendored Bootstrap and Chart.js files locally, removed the external Outfit font load, and deferred the shared JavaScript in dependency order.
- Added a simple SVG favicon.
- Improved copy-button feedback when clipboard access fails and added duplicate-submit protection.
- Added tests for public legal/help pages and key privacy disclosures.

## Files created

- `frontend/templates/legal.html`
- `frontend/static/img/favicon.svg`
- `docs/UPGRADE_REPORT.md`

## Files modified

- `backend/app/dashboard/routes.py`
- `backend/app/__init__.py`
- `backend/tests/test_improvements.py`
- `frontend/templates/base.html`
- `frontend/templates/auth/register.html`
- `frontend/templates/resume/upload.html`
- `frontend/templates/interview/session.html`
- `frontend/static/css/style.css`
- `frontend/static/js/main.js`
- `frontend/static/js/charts.js`
- `README.md`

## Dependencies and database

No Python or JavaScript dependencies were added or removed. Existing Bootstrap and Chart.js vendor assets are reused. No schema or migration changes were made. The existing `upgrade-db` command remains the documented additive migration path for older installations.

## Security and accessibility

The update preserves CSRF-protected actions, authorization rules and private data access. Search is limited to page links and only includes authenticated destinations for signed-in users. External AI consent and server-side answer evaluation were left intact. The shared shell now has a skip link, accessible theme/search/back-to-top labels, keyboard-operable native search dialog and reduced-motion-aware scrolling. Print output omits navigation and interactive controls.

The application has not undergone a full WCAG audit, contrast measurement, penetration test or browser matrix verification. Legal text is a draft and must be checked for the deployment's actual operator, jurisdiction, retention/backups and provider configuration.

## Performance and tests

No benchmark or browser performance measurement could be completed, so no latency or Core Web Vitals claim is made. The main external font and CDN asset requests were removed in favor of local copies already in the project.

Post-change test command:

```powershell
..\..\.venv\Scripts\python.exe -m pytest -q -rs
```

Result: **209 passed, 1 skipped**. The skipped test is the scanned-PDF OCR integration case, which requires the external Tesseract executable. The initial sandboxed invocation could not start because the virtual environment's configured Python 3.13 executable under the user profile was inaccessible (`Access is denied`); the suite was then run successfully with approved execution. A pre-change baseline was not captured. Browser/mobile checks were unavailable and are not claimed as complete.

JavaScript syntax checks passed with `node --check` for `frontend/static/js/main.js` and `frontend/static/js/charts.js`.

## Remaining issues and external configuration

- Tesseract is not installed, so the optional scanned-PDF OCR integration test remains skipped. Install Tesseract to exercise that path.
- Review legal drafts, verify privacy contact configuration (`PRIVACY_EMAIL`), backup retention and jurisdiction-specific legal language before public use.
- For production, configure a strong secret, MySQL credentials, HTTPS, trusted hosts, secure cookies, production WSGI hosting and rate-limit storage. Supply domain/reverse-proxy settings if applicable.
- Manually verify 320px through desktop layouts, keyboard flows, charts in dark mode, report print output and browser console behavior.

## Rollback

No database rollback is needed. Restore the modified files listed above from the pre-upgrade copies or source control. Remove `legal.html` and `favicon.svg` if rolling back newly added files. No user records or uploaded files were changed by this upgrade.

## Launch readiness

Not ready for public launch until the test suite runs successfully, browser and responsive checks are completed, legal drafts are reviewed, and deployment security, HTTPS, domain, database, backup and operator-contact settings are verified.
