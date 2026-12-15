# Deploy SmartPrep on Alwaysdata Free

## Current deployment status

| Item | Result |
| --- | --- |
| Provider and plan | Alwaysdata Public Cloud Free, ₹0/month within the plan limits |
| Hosting account and public HTTPS URL | Pending. No account or site has been verified. |
| Python and database | Choose Python 3.12 and the account's MariaDB service. Local compatibility was checked with Python 3.12.16 and MariaDB 11.8.6. |
| Database state | Local MySQL 8.0.45 verified with a read-only schema check. A separate disposable MariaDB database passed two additive migrations and the synthetic workflow. |
| Mobile and desktop | Local Edge checked 18 pages at 17 viewport sizes. Cloud browser and physical microphone checks are pending. |
| Cloud independence | Pending deployment and an independent HTTPS check. |

The official Free signup link redirected to a signup block during this deployment attempt. Use an existing Free account if you have one. Otherwise, complete email verification and acceptance of terms through the official signup page. Contact Alwaysdata through that page if the block persists. Choose the noncommercial Free offer and use the account address assigned by the provider. [Plans and signup](https://www.alwaysdata.com/en/offers/)

## Free plan limits

Alwaysdata lists 1 GB shared across files, mail, and database storage, 256 MB RAM, one quarter of a CPU, and three days of rolling backups. It supports managed Python WSGI websites, SSH/SFTP, MariaDB, and HTTPS. The free website uses the account's `alwaysdata.net` address. Without payment information the profile stays in restricted mode, which can affect request processing and email. [Free plan limits](https://help.alwaysdata.com/en/docs/admin-billing/billing/public-cloud-prices/) · [Restricted mode](https://help.alwaysdata.com/en/docs/admin-billing/profile/restricted-mode/)

The production environment occupied 388 MiB after the local Linux smoke test. The Python process peaked at about 72 MiB at startup, 237 MiB after the resume, ATS and interview workflow, and 269 MiB after account operations in the already warmed process. Loading NLP/ML and document libraries raises the resident footprint, and password verification needs additional temporary memory. The measured peak exceeds the advertised 256 MB budget. Alwaysdata's actual account usage still needs a separate measurement.

Make memory a release criterion. If the site offers custom uWSGI directives, test one worker and one request thread with `processes = 1`, `threads = 1`, and `enable-threads = true`. Try `reload-on-rss = 180` as a candidate to recycle a worker after expensive requests, then measure a sequence of uploads, evaluations and logins. Recycling won't prevent a single request from exceeding the quota. Verify account memory and process restarts under that workload before sharing the site. [Alwaysdata uWSGI settings](https://changelog.alwaysdata.com/57/detail/) · [uWSGI RSS reload setting](https://uwsgi-docs.readthedocs.io/en/latest/Options.html#reload-on-rss)

The initial setup uses the built-in interview and evaluation engine. Optional OpenAI and Gemini calls need their matching Python SDK, provider credentials, an available model, and user consent. Live Adzuna jobs need `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`. Public GitHub portfolio lookups use GitHub's public API and are subject to its limits. Verify outbound access and enabled providers from the hosting account before promising availability.

## 1. Access the account and stage a release

In [Alwaysdata Admin](https://admin.alwaysdata.com/), confirm the Free subscription and the real account name. In **Remote access → SSH/SFTP**, find the SSH username, hostname and server fingerprint. Add an OpenSSH public key there or to the SSH user's authorized keys using the provider's interface. The private key stays on your computer. On the first connection, compare the fingerprint shown by SSH to the fingerprint in the control panel before accepting. [Alwaysdata SSH](https://help.alwaysdata.com/en/docs/web-hosting/remote-access/ssh/)

Run from the local `smartprep` folder. Replace `ACCOUNT` and `SSH_USER` with the actual values. If using a dedicated identity, pass `-i` with its path to SSH and SCP or load it in your SSH agent.

```powershell
$sshTarget = 'SSH_USER@ssh-ACCOUNT.alwaysdata.net'
$release = Get-Date -Format 'yyyyMMdd-HHmmss'
$archive = Join-Path $env:TEMP "smartprep-$release.zip"
python scripts/package_alwaysdata.py $archive
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed.' }
ssh -o StrictHostKeyChecking=yes $sshTarget 'umask 077 && mkdir -p "$HOME/smartprep/incoming" "$HOME/smartprep/releases" "$HOME/smartprep/shared/uploads"'
if ($LASTEXITCODE -ne 0) { throw 'Remote directory setup failed.' }
scp -o StrictHostKeyChecking=yes $archive "${sshTarget}:smartprep/incoming/"
```

The package uses an explicit file allowlist. It includes Flask code, templates, static assets from `frontend/static`, requirements and SQL migration files. It excludes every environment file, local uploads, test data, logs, virtual environments, Git history and Vercel's duplicated `public` assets. Compare the SHA-256 reported by the packager with `sha256sum` on the server before extracting.

## 2. Create the MariaDB database and private configuration

In **Databases → MySQL**, create a fresh SmartPrep database and a dedicated user with Full access scoped to that database. Use the displayed hostname, database name, and username. Alwaysdata's Full access allows schema creation and upgrade. Start with an empty database and keep the local MySQL data and uploads on the laptop. [Alwaysdata MariaDB and permissions](https://help.alwaysdata.com/en/docs/web-hosting/databases/mariadb/)

In the verified SSH session, set up the private environment file outside the release directory. The prompts read the database password without echoing it. Enter the site hostname with no scheme. The file is created only if it does not already exist.

```bash
umask 077
PYTHON_VERSION=3.12 python - <<'PY'
import getpass
import re
import secrets
from pathlib import Path

target = Path.home() / "smartprep/shared/.env"
if target.exists():
    raise SystemExit("Edit the existing private .env in place.")

def ask(label):
    print(label, end="", flush=True)
    with open("/dev/tty", encoding="utf-8") as terminal:
        return terminal.readline().strip()

site = ask("Alwaysdata website hostname: ").lower()
if not re.fullmatch(r"[a-z0-9-]+\.alwaysdata\.net", site):
    raise SystemExit("Enter the account hostname ending in .alwaysdata.net.")
values = {
    "MYSQL_HOST": ask("MariaDB hostname: "),
    "MYSQL_DATABASE": ask("MariaDB database name: "),
    "MYSQL_USER": ask("MariaDB username: "),
    "MYSQL_PASSWORD": getpass.getpass("MariaDB password: "),
    "MYSQL_PORT": "3306",
    "FLASK_SECRET_KEY": secrets.token_hex(32),
    "PUBLIC_ORIGIN": f"https://{site}",
    "TRUSTED_HOSTS": site,
    "RESUME_STORAGE": "local",
    "AI_PROVIDER": "local",
}
if any(not value or "\n" in value or "\r" in value for value in values.values()):
    raise SystemExit("Enter a nonempty, single-line value for every field.")
with target.open("x", encoding="utf-8") as file:
    for name, value in values.items():
        escaped = value.replace("\\", "\\\\").replace("'", "\\'")
        file.write(f"{name}='{escaped}'\n")
PY
chmod 600 "$HOME/smartprep/shared/.env"
chmod 700 "$HOME/smartprep/shared" "$HOME/smartprep/shared/uploads"
```

Optional names include `PRIVACY_EMAIL`, `MAX_CONTENT_LENGTH`, `AI_PROVIDER`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `AI_MODEL`, `AI_TIMEOUT_SECONDS`, `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `ADZUNA_COUNTRY`, `OCR_ENABLED`, `TESSERACT_CMD`, `OCR_LANG`, and `LIBREOFFICE_PATH`. Keep cloud secrets in this private file. Preserve the same secret key across updates. If creating provider keys, enter them privately over SSH or through the admin panel.

## 3. Install and configure the managed site

Set `release` to the timestamp of the uploaded archive. Run on Alwaysdata. The shell stops if a step fails. Install on the initial release and whenever production requirements change. Test the dependencies before promoting the release.

```bash
set -eu
umask 077
export PYTHON_VERSION=3.12
base="$HOME/smartprep"
release=YYYYMMDD-HHMMSS
sha256sum "$base/incoming/smartprep-$release.zip"
python --version
mkdir "$base/releases/$release"
python -m zipfile -e "$base/incoming/smartprep-$release.zip" "$base/releases/$release"
if [ ! -x "$base/venv/bin/python" ]; then
    python -m venv "$base/venv"
fi
cd "$base/releases/$release"
"$base/venv/bin/python" -m pip install --no-cache-dir --only-binary=:all: -r backend/requirements-production.txt
"$base/venv/bin/python" -m pip check
du -sh "$base/venv" "$base/shared"
"$base/venv/bin/python" -m flask --app wsgi:application upgrade-db
```

`upgrade-db` checks connectivity, creates missing tables and adds missing columns. It uses the same production WSGI app and configuration as the site. Keep the existing site running from its previous directory until the new release passes checks. For the production quota, check the control panel's account usage in addition to the virtual environment size. Optional provider SDKs are listed in `backend/requirements-ai.txt`. Install only the provider you enable, and measure the extra memory and disk use first.

In **Web → Sites**, configure the site at the account's assigned address. If an unused default welcome site occupies that address, edit that entry. If it serves an existing application, preserve it and confirm the intended cutover before editing.

| Setting | Value |
| --- | --- |
| Type | Python WSGI |
| Application path | `/home/ACCOUNT/smartprep/releases/RELEASE/wsgi.py` |
| WSGI callable | `application` |
| Working directory | `/home/ACCOUNT/smartprep/releases/RELEASE` |
| Python version | 3.12 |
| Virtual environment | `/home/ACCOUNT/smartprep/venv` |
| HTTPS | Enable **Redirect HTTP requests to HTTPS**. Check the provider certificate status. |

The WSGI entry point uses production mode and secure cookies and reads `~/smartprep/shared/.env`. Uploads live in `~/smartprep/shared/uploads` and are delivered only through the app's authorized download route. Flask serves static assets from `frontend/static`. Leave HTTP caching off for pages with sessions or private data. The WSGI entry trusts the scheme and client IP supplied by the managed proxy. Refer to `~/admin/logs/uwsgi/SITE_ID.log` after a failed launch. [Python WSGI configuration](https://help.alwaysdata.com/en/docs/web-hosting/languages/python/configuration/) · [Alwaysdata proxy](https://help.alwaysdata.com/en/docs/web-hosting/sites/http-stack/) · [HTTPS certificates](https://help.alwaysdata.com/en/docs/web-hosting/sites/ssl-tls/lets-encrypt/)

### Resume processing

Text PDFs, DOCX and TXT passed locally on Linux. Run `command -v tesseract` and `command -v soffice` on the host. For OCR, also run `tesseract --list-langs` and confirm the configured language, then verify a small scanned PDF and JPG/JPEG/PNG files under the RAM limit. Legacy DOC needs LibreOffice and a writable temporary directory. SmartPrep's existing availability checks show the supported formats on its Upload page. If either executable is absent, ask Alwaysdata about supported user-space binaries. Avoid installing software into the system or enabling a conversion workload whose observed memory usage exceeds the account limit.

## 4. Verify before announcing a live URL

- Confirm HTTP redirects to HTTPS and the certificate validates from an independent client. Check the home page, login page, CSS, JavaScript, and HTTP 404 for configuration files and private paths.
- Register a synthetic user and validate secure session cookies, CSRF protection, protected pages, and login/logout. Use a separate synthetic account to check that resume and report access is denied. Delete the synthetic accounts after testing.
- Upload representative test files and run ATS, skill gaps, written and multiple-choice interview responses, the final interview report, career recommendations, dashboards, and downloads. Check mobile and desktop layouts and browser microphone access over HTTPS.
- Check provider logs and account storage and memory after real requests. Test live integrations only after configuring and authorizing those providers.
- Stop any temporary SmartPrep development server started for verification. Request the public HTTPS URL again from an independent client, such as a phone using mobile data. Record the real URL, TLS result, database connection, runtime memory, and working features.

Local evidence from this deployment attempt:

- Windows pytest: 227 passed, 1 skipped because Tesseract was unavailable. The suite used disposable SQLite, with test doubles for external integrations.
- Windows MySQL: read-only connectivity, 16 application tables and foreign keys verified.
- Linux package and MariaDB: two schema upgrades, synthetic sign-up/login/logout, PDF/DOCX/TXT uploads, ATS evaluation, report downloads, interview answers and report, protected file access, and synthetic account deletion passed. Production settings were exercised using a local WSGI test client.
- Local Edge: 306 viewport measurements, with no horizontal overflow, JavaScript errors, or HTTP failures. The browser used a disposable local SQLite database.
- Alwaysdata deployment, HTTPS, account memory, OCR, legacy DOC conversion, real microphone input, and externally configured API calls remain pending.

## 5. Update, back up, or recover

Build a fresh archive with the packager, upload it through the verified SSH connection, and stage it in a new release directory. Run the dependency and schema checks against the staged release. In **Web → Sites**, change the WSGI path and working directory to the new release and use **Restart** if needed. Repeat the HTTPS and synthetic smoke checks. Keep the previous release until verification is complete. The shared environment and uploads directory carry forward across releases. [Restart a site](https://help.alwaysdata.com/en/docs/web-hosting/sites/restart-a-site/)

Before upgrading dependencies or schema, preserve a protected database backup and a matching snapshot of uploaded files. Use the provider's backup and restoration tools or export via MariaDB's client over a verified SSH session. Keep backups outside the published site and limit access to the account owner. To recover from an application release, point the site back to the previous release and restart. Confirm schema compatibility before rolling back application code. Restore database and uploads together if recovering data, using a separate restore location first. [Alwaysdata backups](https://help.alwaysdata.com/en/docs/web-hosting/backups/)
