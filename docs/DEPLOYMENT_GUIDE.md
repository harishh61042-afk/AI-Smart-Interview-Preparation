# Local and mobile deployment guide

## Current verified local Wi-Fi test

The app was started on the laptop's active Wi-Fi address with debug mode and the reloader disabled. The verified URL is **http://10.148.96.78:5000**. The laptop returned HTTP 200 on that interface for `/`, `/login`, `/register`, `/privacy`, `/static/css/style.css` and `/static/js/main.js`; the app also connected to MySQL (`SELECT 1` returned `1`). Unauthenticated `/dashboard` returned HTTP 302 to `/login?next=%2Fdashboard`. A request with an unapproved Host header returned HTTP 400.

The Wi-Fi network was confirmed as trusted and changed to the Windows Private profile. A firewall rule named `SmartPrep local phone test TCP 5000` allows inbound TCP 5000 only on the Private profile and only from `LocalSubnet`. MySQL port 3306 was not exposed. No public tunnel was opened.

To try it on a phone:

1. Keep the laptop and phone connected to the same trusted Wi-Fi network.
2. Keep the SmartPrep server and laptop running.
3. Open `http://10.148.96.78:5000` in the phone browser and register/sign in.
4. The physical phone was not available to this test, so Wi-Fi client isolation can still prevent the phone from reaching the laptop. The app URL was verified from the laptop using its Wi-Fi address.

This test URL uses HTTP, not HTTPS. Browser speech/microphone APIs may be unavailable at a remote HTTP address; typing remains available. Use HTTPS for remote voice capture. Do not expose this local test server to the public internet.

## Start locally

From PowerShell in `backend`:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start.ps1
```

It listens on `127.0.0.1:5000` with debugger and reloader disabled. Stop with Ctrl+C in that PowerShell session. If your virtual environment is elsewhere, the script checks `backend\.venv` and the workspace `.venv`; otherwise create a venv and install requirements first.

## Enable private Wi-Fi access

Only use on trusted home/office Wi-Fi. Run `backend\enable-private-lan-firewall.ps1` from an elevated PowerShell after confirming the network is trusted. It sets the active Wi-Fi profile to Private and creates one restricted rule for TCP 5000, Private profile and LocalSubnet. It does not open MySQL. The current Windows session has this rule already installed.

Then from `backend`:

```powershell
.\start.ps1 -Lan
```

The startup script refuses LAN mode unless it finds a Private Wi-Fi profile and the restricted firewall rule. It binds to the Wi-Fi adapter address and configures that address as an accepted Flask host. Stop with Ctrl+C. To remove the rule after testing:

```powershell
Remove-NetFirewallRule -DisplayName 'SmartPrep local phone test TCP 5000'
```

Change the Wi-Fi profile back to Public in Windows Settings if that is your normal security setting after testing.

## Database and dependencies

From `backend` with the app's virtual environment active:

```powershell
Get-Service -Name 'MySQL80'
# If stopped, start it from an elevated PowerShell:
Start-Service -Name 'MySQL80'
python -m pip install -r requirements.txt
flask --app run upgrade-db
```

`upgrade-db` creates missing additive tables and applies the existing safe column migration; it does not drop or reset records. The current environment's configured MySQL query succeeded. Confirm the service name on other machines before running `Start-Service`.

## Automated and browser checks

```powershell
python -m pytest -q
node --check ..\frontend\static\js\main.js
node --check ..\frontend\static\js\charts.js
node ..\scripts\responsive_smoke.mjs http://127.0.0.1:5001 ..\docs\screenshots
```

The responsive smoke script expects a disposable Flask server using `TestConfig` at port 5001; see the test command in `RESPONSIVE_TEST_REPORT.md`. It uses Edge and Node built-in APIs, not project runtime dependencies.

No HTTPS tunnel or persistent cloud deployment is configured. An HTTPS tunnel or paid hosting would require separate approval and account credentials. For internet-facing deployment, use a production WSGI server, HTTPS, secured cookies, persistent resume storage, a reviewed reverse-proxy setup and protected MySQL; the Flask development server is for local testing only.

No QR code was generated because this environment has no QR-generation library installed; I did not add a project dependency solely for the QR artifact. Entering the verified URL above on the phone is equivalent.
