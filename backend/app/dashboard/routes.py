"""Landing page, main dashboard and progress history."""
from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..models import ATSEvaluation, CareerRecommendation, InterviewSession, Resume, SkillGapAnalysis
from ..services.ats_scorer import score_label

bp = Blueprint("dashboard", __name__)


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
    evals = ATSEvaluation.query.filter_by(user_id=uid).order_by(ATSEvaluation.created_at.asc()).all()
    sessions = InterviewSession.query.filter_by(user_id=uid, status="completed").order_by(InterviewSession.completed_at.asc()).all()
    latest_eval = evals[-1] if evals else None
    latest_gap = latest_eval.skill_gap if latest_eval else None
    recs = CareerRecommendation.query.filter_by(user_id=uid, is_active=True).all()
    steps, next_step = _workflow(uid)
    in_progress = InterviewSession.query.filter_by(user_id=uid, status="in_progress").order_by(InterviewSession.created_at.desc()).first()
    stats = {
        "resumes": Resume.query.filter_by(user_id=uid, deleted_at=None).count(),
        "evaluations": len(evals),
        "interviews": len(sessions),
        "avg_interview": round(sum(s.avg_score or 0 for s in sessions) / len(sessions), 1) if sessions else None,
        "recs_done": sum(1 for r in recs if r.is_completed),
        "recs_total": len(recs),
    }
    ats_chart = {"labels": [e.created_at.strftime("%d %b") for e in evals[-8:]], "scores": [e.overall_score for e in evals[-8:]]}
    int_chart = {"labels": [f"#{s.id}" for s in sessions[-8:]], "scores": [s.avg_score for s in sessions[-8:]]}
    return render_template("dashboard/dashboard.html", stats=stats, latest_eval=latest_eval, latest_gap=latest_gap,
                           steps=steps, next_step=next_step, in_progress=in_progress, ats_chart=ats_chart,
                           int_chart=int_chart, label=score_label(latest_eval.overall_score) if latest_eval else None,
                           recent_sessions=sessions[-3:][::-1])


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
