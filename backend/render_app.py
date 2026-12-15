"""Production WSGI and schema bootstrap for the Render web service."""
import os
import re
import sys
from threading import BoundedSemaphore

from flask import g, request
from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app
from app.extensions import db
from app.migrations import initialize_schema
from config import Config


def create_render_app():
    required = ("FLASK_SECRET_KEY", "TIDB_HOST", "TIDB_PORT", "TIDB_USER",
                "TIDB_PASSWORD", "TIDB_DATABASE")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise RuntimeError("Set Render environment variables: " + ", ".join(missing))

    hostname = os.getenv("RENDER_EXTERNAL_HOSTNAME") or os.getenv("SMARTPREP_RENDER_HOST")
    if not hostname or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", hostname.lower()):
        raise RuntimeError("Set the Render service hostname.")
    if not re.fullmatch(r"[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+", os.environ["TIDB_HOST"]):
        raise RuntimeError("Set TIDB_HOST to the TLS endpoint hostname.")
    if os.environ["TIDB_HOST"].lower().split(".")[-1].isdigit():
        raise RuntimeError("Use the database certificate hostname for TIDB_HOST.")
    if not 0 < Config.RESUME_STORAGE_BUDGET <= 2 * 1024 ** 3:
        raise RuntimeError("Set RESUME_STORAGE_BUDGET to between 1 byte and 2 GiB.")

    class RenderConfig(Config):
        PRODUCTION = True
        DEBUG = False
        RENDER_DEPLOYMENT = True
        PUBLIC_ORIGIN = f"https://{hostname}"
        TRUSTED_HOSTS = [hostname]
        SESSION_COOKIE_SECURE = True
        REMEMBER_COOKIE_SECURE = True
        RESUME_STORAGE = "database"
        MAX_CONTENT_LENGTH = min(Config.MAX_CONTENT_LENGTH, 5 * 1024 ** 2)
        LOG_FOLDER = ""

    application = create_app(RenderConfig)
    application.wsgi_app = ProxyFix(application.wsgi_app, x_proto=1, x_for=1)

    # Leave the other request thread available while a resume runs OCR, DOC
    # conversion, or ATS. One large document at a time also bounds memory use.
    resume_job = BoundedSemaphore(1)

    @application.before_request
    def limit_resume_processing():
        if request.method == "POST" and request.endpoint in {"resume.upload", "resume.evaluate", "resume.correct_text"}:
            if not resume_job.acquire(blocking=False):
                return "SmartPrep is processing another resume. Please try again shortly.\n", 503, {"Retry-After": "10"}
            g.resume_job_acquired = True

    @application.teardown_request
    def release_resume_processing(_error):
        if g.pop("resume_job_acquired", False):
            resume_job.release()

    @application.get("/healthz")
    def health():
        # Database readiness is checked by the bootstrap before Gunicorn listens.
        return "ok\n", 200, {"Cache-Control": "no-store"}

    return application


application = create_render_app()

if __name__ == "__main__":
    try:
        with application.app_context():
            initialize_schema(db)
    except Exception as error:
        sys.exit(f"Database startup failed ({type(error).__name__}). Check TiDB permissions, DNS, and TLS.")
    print("SmartPrep database schema is ready.", flush=True)
