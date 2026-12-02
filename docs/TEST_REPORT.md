# Test report

## Automated checks

Run from `backend`:

```powershell
..\..\.venv\Scripts\python.exe -m pytest -q
```

The suite covers authentication, resume parsing/ATS, interview flows, ownership boundaries, planner behavior, readiness calculations, resume evidence, and mocked job-provider behavior. Live Adzuna, AI-provider and GitHub calls require external credentials/network and are not part of deterministic tests. OCR integration may be skipped when Tesseract is unavailable.

## Manual checks

The Flask app was reachable at `http://127.0.0.1:5000/` during this upgrade. Recheck the updated server after restart. Browser speech, microphone permissions, visual responsiveness and actual third-party credentials require manual checks in the intended browser/deployment environment.
