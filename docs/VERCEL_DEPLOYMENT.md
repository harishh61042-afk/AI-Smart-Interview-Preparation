# Vercel deployment

SmartPrep runs as a Flask Python Function on Vercel. Static assets are published from `public/static`; the Jinja templates remain in `frontend/templates`.

## Production services

- **Database:** TiDB Cloud Starter, MySQL-compatible. Set `TIDB_HOST`, `TIDB_PORT` (`4000`), `TIDB_DATABASE`, `TIDB_USER`, and `TIDB_PASSWORD`. The app uses PyMySQL over TLS with certificate and hostname verification. TiDB values take precedence over local `MYSQL_*` settings.
- **Resume files:** a **private** Vercel Blob store connected to the project. Vercel injects `BLOB_READ_WRITE_TOKEN` (or its OIDC variables). Files are stored under a server-generated `resumes/` key; downloads go through the owner-checked Flask route. The function's `/tmp` directory is only a parsing cache.
- **Session and host security:** set `FLASK_SECRET_KEY` to a long random value, `SMARTPREP_ENV=production`, `PUBLIC_ORIGIN` to the production HTTPS URL, and `TRUSTED_HOSTS` to the production hostname.

Keep `MAX_CONTENT_LENGTH=5242880`. Scanned-document OCR defaults off on Vercel because the function image does not contain the Tesseract executable; normal PDF, DOCX and TXT parsing remains available. AI provider keys and Adzuna job-search keys are optional.

## Database setup and migrations

After the production TiDB variables are connected to the Vercel project, run the additive migration command once:

```powershell
vercel env run -e production -- python backend/migrate_cloud.py
```

The runner calls `db.create_all()` for missing tables and `upgrade_schema()` to add missing columns without deleting existing rows. It is safe to rerun.

## Deployment

The root `requirements.txt`, `api/index.py`, `vercel.json`, `.python-version`, and `public/static/` configure the Vercel build. Use a private Blob store. Do not set `RESUME_STORAGE=local` in a deployed environment; function filesystems are temporary.

## Free usage

Vercel Hobby and TiDB Cloud Starter have free usage quotas. TiDB Starter currently includes up to 5 GiB row storage and 50 million request units per month for an eligible MySQL-compatible cluster. Vercel Blob Hobby includes 1 GB-month storage, 10,000 simple operations, 2,000 advanced operations and 10 GB transfer per month. Service limits apply; traffic beyond free allowances may be throttled or unavailable.
