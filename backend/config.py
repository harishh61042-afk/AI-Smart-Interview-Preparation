"""Application configuration. All secrets come from environment variables."""
import os
import secrets
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))            # .../smartprep/backend
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend"))   # .../smartprep/frontend (HTML, CSS, JS)
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _mysql_uri():
    user = quote_plus(os.getenv("MYSQL_USER", "root"))
    password = quote_plus(os.getenv("MYSQL_PASSWORD", ""))
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    name = os.getenv("MYSQL_DATABASE", "smart_interview_db")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}?charset=utf8mb4"


class Config:
    PRODUCTION = os.getenv("SMARTPREP_ENV", "development").lower() == "production"
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY") or (None if PRODUCTION else secrets.token_hex(32))
    PUBLIC_ORIGIN = os.getenv("PUBLIC_ORIGIN", "").rstrip("/")
    TRUSTED_HOSTS = [host.strip() for host in os.getenv("TRUSTED_HOSTS", "").split(",") if host.strip()] or None
    PRIVACY_EMAIL = os.getenv("PRIVACY_EMAIL", "").strip()
    MAX_FORM_PARTS = 32
    # Keep local edits immediately visible; allow a short browser cache in production.
    SEND_FILE_MAX_AGE_DEFAULT = 3600 if PRODUCTION else 0
    SQLALCHEMY_HIDE_PARAMETERS = True
    SQLALCHEMY_DATABASE_URI = _mysql_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280, "hide_parameters": True}

    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 5 * 1024 * 1024))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

    # OCR for scanned PDFs (needs the Tesseract program, see README). Turn off with OCR_ENABLED=false.
    OCR_ENABLED = os.environ.get("OCR_ENABLED", "true").lower() in ("1", "true", "yes")
    TESSERACT_CMD = os.environ.get("TESSERACT_CMD", "")      # leave empty to auto-detect
    OCR_LANG = os.environ.get("OCR_LANG", "eng")
    OCR_MAX_PAGES = int(os.environ.get("OCR_MAX_PAGES", "4"))
    OCR_DPI = int(os.environ.get("OCR_DPI", "200"))
    LIBREOFFICE_PATH = os.environ.get("LIBREOFFICE_PATH", "")
    LOG_FOLDER = os.path.join(BASE_DIR, "logs")
    ALLOWED_EXTENSIONS = {"pdf", "docx", "doc", "txt", "jpg", "jpeg", "png"}

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = PRODUCTION
    REMEMBER_COOKIE_SECURE = PRODUCTION
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8

    WTF_CSRF_ENABLED = True

    AI_PROVIDER = os.getenv("AI_PROVIDER", "local").lower()
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    AI_MODEL = os.getenv("AI_MODEL", "")
    AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", 30))

    ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "")
    ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "")
    ADZUNA_COUNTRY = os.getenv("ADZUNA_COUNTRY", "in")
    JOB_API_TIMEOUT_SECONDS = int(os.getenv("JOB_API_TIMEOUT_SECONDS", 6))

    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_ENABLED = True

    # Configurable ATS weights (must sum to 1.0)
    ATS_WEIGHTS = {
        "keyword_coverage": 0.40,
        "section_completeness": 0.25,
        "formatting": 0.15,
        "skills_experience": 0.20,
    }
    # Configurable answer rubric weights
    RUBRIC_WEIGHTS = {
        "relevance": 0.25,
        "correctness": 0.30,
        "completeness": 0.20,
        "clarity": 0.15,
        "examples": 0.10,
    }
    # HR / behavioural questions: less weight on "correctness", more on structure and examples
    RUBRIC_WEIGHTS_SOFT = {
        "relevance": 0.30,
        "correctness": 0.10,
        "completeness": 0.20,
        "clarity": 0.20,
        "examples": 0.20,
    }


class TestConfig(Config):
    TESTING = True
    PRODUCTION = False
    PUBLIC_ORIGIN = ""
    TRUSTED_HOSTS = None
    PRIVACY_EMAIL = ""
    SESSION_COOKIE_SECURE = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False
    AI_PROVIDER = "local"
    SECRET_KEY = "test-secret"
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads_test")
    OCR_ENABLED = False   # tests must not depend on Tesseract being installed
