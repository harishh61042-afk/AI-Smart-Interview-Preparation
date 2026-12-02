"""Live job search through a configured provider, plus private saved jobs."""
from collections import Counter
from datetime import datetime, timezone

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy.exc import IntegrityError

from ..extensions import db, limiter
from ..models import SavedJob
from ..services.job_providers import AdzunaProvider, JobProviderError, validate_adzuna_url
from ..services.skill_analyzer import analyze_skill_gap, count_skill_mentions, with_soft_skills
from ..utils import latest_resume

bp = Blueprint("jobs", __name__, url_prefix="/jobs")


def _provider():
    cfg = current_app.config
    return AdzunaProvider(cfg.get("ADZUNA_APP_ID"), cfg.get("ADZUNA_APP_KEY"),
                          cfg.get("ADZUNA_COUNTRY", "in"), cfg.get("JOB_API_TIMEOUT_SECONDS", 6))


def _job_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="smartprep-saved-job-v1")


def _market_insights(jobs):
    titles = Counter(job["title"] for job in jobs if job["title"])
    words = "\n".join(job["description"] for job in jobs)
    counts = count_skill_mentions(words)
    requested = list(counts.items())
    return {"roles": titles.most_common(5), "skills": sorted((x for x in requested if x[1]), key=lambda x: (-x[1], x[0]))[:8]}


@bp.route("/")
@login_required
@limiter.limit("12 per hour", methods=["GET"])
def index():
    query = (request.args.get("q") or "").strip()[:100]
    location = (request.args.get("location") or "").strip()[:100]
    full_time = request.args.get("full_time") == "1"
    try:
        page = min(max(int(request.args.get("page", "1")), 1), 10)
    except (TypeError, ValueError):
        page = 1
    provider = _provider()
    results, error, retrieval_time, insights = None, None, None, None
    resume = latest_resume()
    if query and provider.configured:
        try:
            results = provider.search(query, location, page, full_time)
            retrieval_time = datetime.now(timezone.utc)
            insights = _market_insights(results["jobs"])
            grouped = with_soft_skills(resume.analysis.skills, resume.analysis.soft_skills) if resume and resume.analysis else {}
            for job in results["jobs"]:
                gap = analyze_skill_gap(grouped, job["description"], job["title"])
                job["match"] = gap
                payload = {k: job[k] for k in ("id", "title", "company", "location", "apply_url")}
                payload["published_at"] = job["published_at"].isoformat() if job["published_at"] else None
                job["save_token"] = _job_serializer().dumps(payload) if job["apply_url"] else None
        except JobProviderError as exc:
            error = str(exc)
    elif query:
        error = "Live listings are not configured. Continue with manual job-description analysis or configure Adzuna credentials."

    return render_template("jobs/index.html", query=query, location=location, full_time=full_time, page=page,
                           configured=provider.configured, results=results, error=error, retrieval_time=retrieval_time,
                           insights=insights, resume=resume,
                           saved_ids={row.external_id for row in SavedJob.query.filter_by(user_id=current_user.id, source="adzuna")})


@bp.post("/save")
@login_required
@limiter.limit("60 per hour")
def save():
    token = request.form.get("job_token", "")
    try:
        job = _job_serializer().loads(token, max_age=3600)
    except SignatureExpired:
        flash("That listing is too old to save. Search again to refresh it.", "warning")
        return redirect(url_for("jobs.index"))
    except BadSignature:
        abort(400)
    apply_url = validate_adzuna_url(job.get("apply_url"))
    if not job.get("id") or not job.get("title") or not apply_url:
        abort(400)
    published_at = job.get("published_at")
    try:
        published_at = datetime.fromisoformat(published_at) if published_at else None
    except (TypeError, ValueError):
        published_at = None
    row = SavedJob(user_id=current_user.id, source="adzuna", external_id=str(job["id"])[:100],
                   title=str(job["title"])[:255], company=str(job.get("company") or "")[:255] or None,
                   location=str(job.get("location") or "")[:255] or None, apply_url=apply_url, published_at=published_at)
    db.session.add(row)
    try:
        db.session.commit()
        flash("Job saved to your private list.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("This job is already in your saved list.", "info")
    return redirect(url_for("jobs.index", q=request.form.get("q", ""), location=request.form.get("location", ""), page=request.form.get("page", 1)))


@bp.route("/saved")
@login_required
def saved():
    jobs = SavedJob.query.filter_by(user_id=current_user.id).order_by(SavedJob.saved_at.desc()).limit(100).all()
    return render_template("jobs/saved.html", jobs=jobs)


@bp.post("/saved/<int:job_id>/delete")
@login_required
def delete_saved(job_id):
    row = db.session.get(SavedJob, job_id)
    if row is None or row.user_id != current_user.id:
        abort(404)
    db.session.delete(row)
    db.session.commit()
    flash("Saved job removed.", "info")
    return redirect(url_for("jobs.saved"))
