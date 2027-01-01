"""Landing page, main dashboard and progress history."""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from ..models import (ATSEvaluation, CareerRecommendation, InterviewSession, PreparationPlan, Resume,
                      ResumeDraft, SavedJob, SkillGapAnalysis)
from ..resume import storage
from ..services.ats_scorer import score_label
from ..services.readiness import calculate_readiness
from ..utils import remove_file
from ..extensions import db, limiter

bp = Blueprint("dashboard", __name__)


@bp.route("/privacy")
def privacy():
    return render_template("legal.html", page="privacy", updated="30 November 2026")


@bp.route("/terms")
def terms():
    return render_template("legal.html", page="terms", updated="30 November 2026")


@bp.route("/cookies")
def cookies():
    return render_template("legal.html", page="cookies", updated="30 November 2026")


@bp.route("/help")
def help_page():
    return render_template("legal.html", page="help", updated="30 November 2026")


@bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))
    return render_template("index.html")


def _workflow(user_id):
    """Which steps of the integrated workflow the user has completed (from real records)."""
    has_resume = Resume.query.filter_by(user_id=user_id, deleted_at=None).count() > 0
    has_eval = ATSEvaluation.query.filter_by(user_id=user_id).count() > 0
    has_gap = SkillGapAnalysis.query.filter_by(user_id=user_id).count() > 0
    has_interview = InterviewSession.query.filter_by(user_id=user_id, status="completed").count() > 0
    has_recs = CareerRecommendation.query.filter_by(user_id=user_id).count() > 0
    steps = [
        ("Upload resume", has_resume, url_for("resume.upload")),
        ("ATS evaluation", has_eval, url_for("resume.upload")),
        ("Skill-gap analysis", has_gap, url_for("skills.index")),
        ("Mock interview", has_interview, url_for("interview.index")),
        ("Career plan", has_recs, url_for("career.index")),
    ]
    next_step = next((s for s in steps if not s[1]), None)
    return steps, next_step


@bp.route("/dashboard")
@login_required
def dashboard():
    uid = current_user.id
    evaluation_query = ATSEvaluation.query.filter_by(user_id=uid)
    completed_query = InterviewSession.query.filter_by(user_id=uid, status="completed")
    evaluation_count = evaluation_query.count()
    interview_count = completed_query.count()
    average_interview = completed_query.with_entities(
        func.avg(func.coalesce(InterviewSession.avg_score, 0))).scalar()
    # Only the latest eight records are charted. Do not load complete history on every dashboard visit.
    evals = evaluation_query.order_by(ATSEvaluation.created_at.desc()).limit(8).all()[::-1]
    sessions = completed_query.order_by(InterviewSession.completed_at.desc()).limit(8).all()[::-1]
    latest_eval = evals[-1] if evals else None
    latest_gap = latest_eval.skill_gap if latest_eval else None
    rec_query = CareerRecommendation.query.filter_by(user_id=uid, is_active=True)
    steps, next_step = _workflow(uid)
    in_progress = InterviewSession.query.filter_by(user_id=uid, status="in_progress").order_by(InterviewSession.created_at.desc()).first()
    stats = {
        "resumes": Resume.query.filter_by(user_id=uid, deleted_at=None).count(),
        "evaluations": evaluation_count,
        "interviews": interview_count,
        "avg_interview": round(float(average_interview), 1) if average_interview is not None else None,
        "recs_done": rec_query.filter_by(is_completed=True).count(),
        "recs_total": rec_query.count(),
    }
    ats_chart = {"labels": [e.created_at.strftime("%d %b") for e in evals[-8:]], "scores": [e.overall_score for e in evals[-8:]]}
    int_chart = {"labels": [f"#{s.id}" for s in sessions[-8:]], "scores": [s.avg_score for s in sessions[-8:]]}
    readiness = calculate_readiness(
        latest_eval.overall_score if latest_eval else None,
        stats["avg_interview"],
        latest_gap.coverage_pct if latest_gap else None,
    )
    return render_template("dashboard/dashboard.html", stats=stats, latest_eval=latest_eval, latest_gap=latest_gap,
                           steps=steps, next_step=next_step, in_progress=in_progress, ats_chart=ats_chart,
                           int_chart=int_chart, label=score_label(latest_eval.overall_score) if latest_eval else None,
                           recent_sessions=sessions[-3:][::-1], readiness=readiness)


@bp.post("/dashboard/reset")
@login_required
@limiter.limit("3 per hour")
def reset_workspace():
    """Remove this user's resume and preparation history while preserving their account."""
    user_id = current_user.id
    resumes = Resume.query.filter_by(user_id=user_id).all()
    evaluations = ATSEvaluation.query.filter_by(user_id=user_id).all()
    sessions = InterviewSession.query.filter_by(user_id=user_id).all()
    plans = PreparationPlan.query.filter_by(user_id=user_id).all()
    recommendations = CareerRecommendation.query.filter_by(user_id=user_id).all()
    saved_jobs = SavedJob.query.filter_by(user_id=user_id).all()
    drafts = ResumeDraft.query.filter_by(user_id=user_id).all()
    stored_files = [resume.stored_filename for resume in resumes]

    # The DB-backed store updates its shared byte counter inside this transaction.
    if storage.uses_database():
        storage.remove(user_id)

    for record in (*evaluations, *sessions, *plans, *recommendations, *saved_jobs, *drafts, *resumes):
        db.session.delete(record)
    db.session.commit()

    if not storage.uses_database():
        for stored_filename in stored_files:
            remove_file(stored_filename)

    flash("Your resumes, reports, interviews, saved jobs, plans and builder drafts were deleted. Your account and profile remain.", "info")
    return redirect(url_for("dashboard.dashboard"))


@bp.route("/history")
@login_required
def history():
    uid = current_user.id
    return render_template(
        "dashboard/history.html",
        resumes=Resume.query.filter_by(user_id=uid).order_by(Resume.created_at.desc()).all(),
        evaluations=ATSEvaluation.query.filter_by(user_id=uid).order_by(ATSEvaluation.created_at.desc()).all(),
        gaps=SkillGapAnalysis.query.filter_by(user_id=uid).order_by(SkillGapAnalysis.created_at.desc()).all(),
        sessions=InterviewSession.query.filter_by(user_id=uid).order_by(InterviewSession.created_at.desc()).all())
