"""Application factory."""
import logging
import os
import re
from logging.handlers import RotatingFileHandler

from flask import Flask, flash, redirect, render_template, request, url_for
from markupsafe import Markup, escape

from config import FRONTEND_DIR, Config
from .extensions import csrf, db, limiter, login_manager


def create_app(config_object=Config):
    # The user interface lives in the sibling "frontend" folder (templates/ = HTML, static/ = CSS, JS, images);
    # everything in this "backend" folder is Python (routes, models, services, config).
    app = Flask(__name__, template_folder=os.path.join(FRONTEND_DIR, "templates"),
                static_folder=os.path.join(FRONTEND_DIR, "static"), static_url_path="/static")
    app.config.from_object(config_object)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    _configure_logging(app)

    from .auth.routes import bp as auth_bp
    from .career.routes import bp as career_bp
    from .dashboard.routes import bp as dashboard_bp
    from .interview.routes import bp as interview_bp
    from .resume.routes import bp as resume_bp
    from .skills.routes import bp as skills_bp

    for bp in (dashboard_bp, auth_bp, resume_bp, skills_bp, interview_bp, career_bp):
        app.register_blueprint(bp)

    _register_error_handlers(app)
    _register_template_helpers(app)
    return app


def _configure_logging(app):
    """Log to logs/app.log. Never log passwords, API keys or resume text."""
    if app.config.get("TESTING"):
        return
    os.makedirs(app.config["LOG_FOLDER"], exist_ok=True)
    handler = RotatingFileHandler(os.path.join(app.config["LOG_FOLDER"], "app.log"),
                                  maxBytes=500_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)


def _register_error_handlers(app):
    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(_e):
        flash("That file is too large. The maximum upload size is 5 MB.", "danger")
        return redirect(url_for("resume.upload"))

    @app.errorhandler(429)
    def rate_limited(_e):
        return render_template("errors/429.html"), 429

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def _register_template_helpers(app):
    from .services.ai_provider import get_ai_status

    @app.context_processor
    def inject_globals():
        return {"ai_status": get_ai_status()}

    @app.template_filter("dt")
    def format_dt(value):
        return value.strftime("%d %b %Y, %H:%M") if value else "—"

    @app.template_filter("d")
    def format_d(value):
        return value.strftime("%d %b %Y") if value else "—"

    @app.template_filter("score")
    def format_score(value):
        return "—" if value is None else f"{value:.1f}"

    @app.template_filter("itype")
    def interview_type_label(value):
        return {"technical": "Technical", "mixed": "Mixed", "hr": "HR & behavioural", "behavioral": "HR & behavioural"}.get(
            value, (value or "").title())

    @app.template_filter("code")
    def inline_code(value):
        """Escape the text first, then turn `backticks` into <code>. Safe for question and option text."""
        return Markup(re.sub(r"`([^`\n]+)`", r"<code>\1</code>", str(escape(value or ""))))

    @app.template_filter("nav_active")
    def nav_active(endpoint, prefix):
        return "active" if (endpoint or "").startswith(prefix) else ""
