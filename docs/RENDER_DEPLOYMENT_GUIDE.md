# Deploy SmartPrep on Render Free with TiDB Cloud

## Deployment record

| Item | Value |
| --- | --- |
| GitHub repository | [AI Smart Interview Preparation](https://github.com/harishh61042-afk/AI-Smart-Interview-Preparation) |
| Deployment branch | `deploy/render` |
| Render service and HTTPS URL | `smartprep-07av`, Singapore region. [Live SmartPrep site](https://smartprep-07av.onrender.com/) · [Service dashboard](https://dashboard.render.com/web/srv-dcgnkk0473hc73b0509g) |
| Compute and monthly cost | Render Free and TiDB Cloud Starter at a zero spending limit, ₹0/month within their allowances |
| Database | TiDB Cloud Starter, MySQL-compatible, in Singapore. The `smartprep` schema uses verified TLS, and the instance has a zero monthly spending limit. |
| Runtime | Python 3.12, one Gunicorn worker and two request threads. Resume processing is limited to one job at a time so health checks can respond during conversion. |
| Build | Render builds the root `Dockerfile`. |
| Start | `sh /app/scripts/start_render.sh` applies additive migrations, then serves `backend/render_app.py` on `0.0.0.0:$PORT`. |
| Health check | `/healthz`. Database connectivity and schema initialization are checked before startup. |
| Resume storage | Private TiDB `resume_files` table. Original files and their metadata commit together. |

Render Free provides 512 MB RAM and 0.1 CPU. It shares 750 free instance hours per workspace, sleeps after 15 minutes idle, and can take about a minute to wake. Its filesystem is temporary and it has no SSH shell, persistent disk, or one-off jobs. Bandwidth, build minutes, and high outbound traffic are subject to provider limits. TiDB Cloud Starter includes 5 GiB of row storage, 5 GiB of column storage, and 50 million Request Units per month. Leave TiDB spending at zero and monitor consumption in both dashboards. [Render Free limits](https://render.com/docs/free) · [Render compute plans](https://render.com/docs/compute-plans) · [TiDB Starter usage](https://docs.pingcap.com/tidbcloud/serverless-limitations/)

## 1. Provision TiDB Cloud

1. Use **Create Resource → Starter → MySQL Compatible** in [TiDB Cloud](https://tidbcloud.com/). Set the spending limit to **0** and verify the free entitlement before creating it. The Blueprint selects Singapore, so choose Singapore on AWS for TiDB if available.
2. In **Connect → Public → General**, keep the hostname, port and username prefix shown by TiDB. Connect as the database administrator with verified TLS. Create a clean `smartprep` schema and a dedicated `smartprep_app` database user. Use a password generator and a **private** SQL client session.
3. Give that user `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER`, `INDEX`, and `REFERENCES` on `smartprep.*` for startup migrations and application queries. Do not use the database root account as the web service credential. Use the prefixed app username shown by TiDB when connecting.
4. If the instance offers an IP allowlist for the public endpoint, restrict it to the Render service's outbound ranges and any administrator address you need. Render shows its actual ranges under **Connect → Outbound**.

[Create a Starter instance](https://docs.pingcap.com/tidbcloud/create-tidb-cluster-serverless/) · [Create a database](https://docs.pingcap.com/developer/dev-guide-create-database/) · [TiDB TLS setup](https://docs.pingcap.com/tidbcloud/secure-connections-to-serverless-clusters/) · [Render outbound addresses](https://render.com/docs/outbound-ip-addresses)

## 2. Create the Render service

Use **New → Blueprint** in the [Render Dashboard](https://dashboard.render.com/) to connect the existing GitHub repo. Authorize the Render GitHub app for this repository if prompted. Select the `deploy/render` branch and review `render.yaml`. Confirm that the new web service says **Free**. Keep the `smartprep` name if it's available. The service may receive a different `onrender.com` hostname. Render provides that hostname to SmartPrep for trusted hosts, cookies, and CSRF.

Enter secrets through Render's environment settings. The Blueprint generates `FLASK_SECRET_KEY`. Save the same secret across deployments to preserve sessions. For a manually configured Docker service, use the root `Dockerfile`, the image's default command, port `10000` unless Render supplies another `PORT`, and `/healthz`.

| Environment variable | Value |
| --- | --- |
| `FLASK_SECRET_KEY` | Blueprint-generated random value |
| `TIDB_HOST` | TLS hostname from the TiDB connection dialog |
| `TIDB_PORT` | Usually `4000` for Starter. Use the value in the connection dialog. |
| `TIDB_DATABASE` | The new `smartprep` database |
| `TIDB_USER`, `TIDB_PASSWORD` | Dedicated app user with the required TiDB prefix and its password |
| `TIDB_SSL_CA` | Optional alternative CA bundle path. The default uses the system trust store. |
| `AI_PROVIDER` | `local` by default. Optional `openai` or `gemini` requires its API key and a supported `AI_MODEL`. |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` | Optional live job search credentials |
| `RESUME_STORAGE_BUDGET` | Default 1 GiB for original files, max configurable 2 GiB. TiDB also counts database records and indexes. |
| `OCR_ENABLED`, `OCR_LANG` | Defaults to enabled with English OCR. |
| `LIBREOFFICE_TIMEOUT_SECONDS` | Defaults to 75 seconds on Render's limited CPU. |

With Docker, Render can make service variables available as build arguments. The Dockerfile never consumes or copies secrets. `.dockerignore` permits only the needed application sources and asset directories. [Render Docker](https://render.com/docs/docker) · [Blueprint fields](https://render.com/docs/blueprint-spec)

## 3. Migrations, privacy, and verification

The startup process obtains a database-scoped advisory lock, creates missing tables and adds missing columns. It starts Gunicorn only if this succeeds. Startup can be repeated. No real local data is needed for a clean deployment.

Resume originals use bounded binary rows so they fit under TiDB's per-row limit. Uploads reserve space transactionally and release it when a resume or account is deleted. Only sign-in and ownership-checked routes deliver original files. OCR and DOC conversion use private temporary directories. Reports are regenerated from the saved records. The Docker image includes Tesseract English and LibreOffice Writer. [TiDB transaction limits](https://docs.pingcap.com/tidbcloud/transaction-overview/)

On the live site, verify the TLS certificate, health response, registration, protected routes, secure cookies, dark mode, and responsive navigation. With synthetic accounts, upload representative PDF, DOC, DOCX, JPG, JPEG, PNG and TXT files, including a scanned PDF. Exercise ATS, skill gaps, interview answers, reports and account deletion. Verify that a new deployment retrieves the original saved file with the same bytes after the first app instance has been replaced. Check a second account receives 404 for the first account's resumes. Verify memory in Render metrics with a warmed worker and concurrent requests. For microphone access use an actual supported HTTPS browser and grant permission yourself.

Check Render build and runtime logs if `/healthz` fails. A database startup error usually means a wrong TiDB hostname, prefix, schema name, grant, or unreachable endpoint. TLS failures should be fixed by checking the hostname and CA trust. If DOC or OCR requests time out at the Free CPU limit, check the document size, OCR page count, and runtime memory and logs before changing timeouts. If a concurrent resume job receives HTTP 503, wait for the active conversion to finish and retry. Sleep-related cold starts are expected. Avoid synthetic keep-alive traffic. [Render health checks](https://render.com/docs/health-checks)

### Local evidence

- Baseline Windows suite reproduced 227 passing and one OCR skip. After database storage changes Windows returned 230 passing and one skip, with Tesseract unavailable there. The final Linux suite passed all 231 tests with Tesseract available.
- The Blueprint passed validation against Render's published JSON schema.
- A local TiDB 8.5.5 container passed verified TLS 1.3, rejected a hostname mismatch, created 18 tables and 20 foreign keys, and round-tripped a 5 MiB binary value. Repeated migration runs and deletion with quota reclamation passed.
- Under local Docker limits of 512 MiB and 0.1 CPU, the full synthetic workflow peaked at 325.9 MiB. It exercised PDF, DOC, DOCX, JPG, JPEG, PNG, TXT and a scanned PDF, plus ATS, interview feedback and report downloads. All eight originals remained byte-identical after replacing the web container. Cross-account reads were denied.
- With the final two-thread Gunicorn configuration, an HTTP health check returned in 0.05 seconds during legacy DOC conversion and a parallel upload received a retry response. That scenario peaked at 239.5 MiB. Render's own runtime usage will need measurement after deployment.
- Previous local Edge checks measured 18 pages across 17 mobile and desktop widths with no horizontal overflow, JavaScript errors or HTTP failures. These used a disposable SQLite database and were browser emulation.
- The previous Alwaysdata candidate peaked near 269 MiB on local Linux. Treat this as prior evidence, not a Render measurement. [Alwaysdata history](ALWAYSDATA_DEPLOYMENT_GUIDE.md)
- Render reported the service live on the Free plan. Public HTTPS, the health check, static CSS, and the cloud schema of 18 tables and 20 foreign keys were verified. The cloud accepted synthetic PDF, DOC, DOCX, JPG, JPEG, PNG, TXT, and scanned PDF uploads. A physical phone and microphone remain untested.

## 4. Future updates and recovery

Commit reviewed changes to the deployment branch and push to GitHub. Render's Blueprint deploys each new commit on `deploy/render`. Keep local development on the existing working branch and merge reviewed commits into the deploy branch. In the dashboard, verify the new commit, build logs, health, and synthetic upload/download before sharing the update.

Keep a protected TiDB backup or logical export using verified TLS. Include both resume metadata and binary rows in the same backup. Restore to a separate database first and validate ownership, counts, and sample downloads before switching the service. Confirm current Free backup and retention availability in TiDB Cloud. For a code rollback, deploy the prior commit after checking schema compatibility. Keep environment secrets in the dashboard and out of database dumps and Git.
