"""Alwaysdata Python WSGI entry point. Run Flask CLI migrations against this same app."""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from werkzeug.middleware.proxy_fix import ProxyFix

ROOT = Path(__file__).resolve().parent
SHARED = Path.home() / "smartprep" / "shared"
os.environ.setdefault("SMARTPREP_ENV_FILE", str(SHARED / ".env"))
load_dotenv(os.environ["SMARTPREP_ENV_FILE"], interpolate=False)

os.environ["SMARTPREP_ENV"] = "production"
os.environ["FLASK_DEBUG"] = "0"
os.environ.setdefault("SMARTPREP_UPLOAD_FOLDER", str(SHARED / "uploads"))
os.environ.setdefault("SMARTPREP_LOG_FOLDER", "")  # use the managed uWSGI error log
for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(variable, "1")

required = ("FLASK_SECRET_KEY", "MYSQL_HOST", "MYSQL_DATABASE", "MYSQL_USER",
            "MYSQL_PASSWORD", "PUBLIC_ORIGIN", "TRUSTED_HOSTS")
missing = [name for name in required if not os.environ.get(name)]
if missing:
    raise RuntimeError("Configure Alwaysdata environment variables: " + ", ".join(missing))
if os.environ["MYSQL_HOST"].lower() in {"localhost", "127.0.0.1", "::1"}:
    raise RuntimeError("Use the Alwaysdata database hostname for MYSQL_HOST.")
if not os.environ["PUBLIC_ORIGIN"].startswith("https://"):
    raise RuntimeError("Set PUBLIC_ORIGIN to the site's HTTPS address.")

sys.path.insert(0, str(ROOT / "backend"))
from run import app as application  # noqa: E402

# Alwaysdata strips these headers from incoming requests and sets its own values.
# Apply this only to the app served behind Alwaysdata's managed reverse proxy.
application.wsgi_app = ProxyFix(application.wsgi_app, x_for=1, x_proto=1)
