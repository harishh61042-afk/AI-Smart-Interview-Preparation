"""Module 5: career & learning recommendations built from the other modules' results."""
from collections import defaultdict

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..extensions import db, limiter
from ..forms import EmptyForm
from ..models import AnswerEvaluation, CareerRecommendation, InterviewAnswer, InterviewQuestion, InterviewSession, utcnow
from ..services.career_recommender import CATEGORY_LABELS, PRIORITY_ORDER, build_recommendations, build_roadmap
from ..services.skill_analyzer import flat_skills
from ..utils import completed_sessions, get_owned_or_404, latest_evaluation, latest_resume

bp = Blueprint("career", __name__, url_prefix="/career")


def collect_profile(user):
    """Gather real analysis results for this user into the recommender's input format."""
    ev = latest_evaluation()
    resume = ev.resume if ev and ev.resume and not ev.resume.is_deleted else latest_resume()
    profile = {"role": (ev.job_title if ev else None) or user.target_role, "goals": user.career_goals or "",
               "resume_skills": flat_skills(resume.analysis.skills) if resume and resume.analysis else [],
               "missing": [], "related": [], "ats": None, "interview": None}
    if ev:
        profile["ats"] = {"overall": ev.overall_score, "missing_sections": ev.missing_sections or []}
        if ev.skill_gap:
            for it in ev.skill_gap.items:
                row = {"skill": it.skill, "priority": it.priority, "learning_topic": it.learning_topic,
                       "practice_idea": it.practice_idea, "reason": it.reason, "related_to": it.related_to}
                if it.status == "missing":
                    profile["missing"].append(row)
                elif it.status == "related":
                    profile["related"].append(row)
    sessions = completed_sessions()
    if sessions:
        rows = (db.session.query(InterviewQuestion.topic, AnswerEvaluation.score, AnswerEvaluation.missing_concepts)
                .join(InterviewAnswer, InterviewAnswer.question_id == InterviewQuestion.id)
                .join(AnswerEvaluation, AnswerEvaluation.answer_id == InterviewAnswer.id)
                .join(InterviewSession, InterviewSession.id == InterviewQuestion.session_id)
                .filter(InterviewSession.user_id == user.id).all())
        scores, missing = defaultdict(list), defaultdict(list)
        for topic, score, miss in rows:
            scores[topic or "General"].append(score)
            missing[topic or "General"] += list(miss or [])
        weak = [{"topic": t, "avg": round(sum(v) / len(v), 1), "missing": list(dict.fromkeys(missing[t]))}
                for t, v in scores.items() if sum(v) / len(v) < 7]
        weak.sort(key=lambda w: w["avg"])
        profile["interview"] = {"sessions": len(sessions), "avg": round(sum(s.avg_score or 0 for s in sessions) / len(sessions), 1),
                                "weak_topics": weak}
    return profile


def sync_recommendations(user, new_recs):
    """Insert/update recommendations by source_key. Completion state is never reset; items that
    are no longer suggested are kept as inactive history instead of being deleted."""
    existing = {r.source_key: r for r in CareerRecommendation.query.filter_by(user_id=user.id)}
    keys = set()
    for rec in new_recs:
        keys.add(rec["source_key"])
        row = existing.get(rec["source_key"])
        if row is None:
            db.session.add(CareerRecommendation(user_id=user.id, **rec))
        else:
            for field in ("category", "title", "detail", "priority", "reason", "resource_title", "resource_url"):
                setattr(row, field, rec[field])
            row.is_active = True
    for key, row in existing.items():
        if key not in keys:
            row.is_active = False
    db.session.commit()


def prerequisites():
    missing = []
    if latest_resume() is None:
        missing.append(("Upload a resume", url_for("resume.upload")))
    if latest_evaluation() is None:
        missing.append(("Run an ATS & skill-gap analysis against a job description", url_for("resume.upload")))
    return missing


@bp.route("/")
@login_required
def index():
    ev = latest_evaluation()
    has_interview = bool(completed_sessions())
    if ev is None and not has_interview:
        return render_template("career/recommendations.html", blocked=prerequisites(), recs=[], roadmap=[], history=[])
    q = CareerRecommendation.query.filter_by(user_id=current_user.id)
    if q.count() == 0:
        sync_recommendations(current_user, build_recommendations(collect_profile(current_user)))
    active = q.filter_by(is_active=True).all()
    active.sort(key=lambda r: (r.is_completed, PRIORITY_ORDER.get(r.priority, 3), r.id))
    history = CareerRecommendation.query.filter_by(user_id=current_user.id, is_active=False).order_by(CareerRecommendation.updated_at.desc()).all()
    roadmap = build_roadmap([{"category": r.category, "obj": r} for r in active])
    done = sum(1 for r in active if r.is_completed)
    return render_template("career/recommendations.html", blocked=None, recs=active, roadmap=roadmap, history=history,
                           labels=CATEGORY_LABELS, done=done, form=EmptyForm(), no_interview=not has_interview,
                           profile=collect_profile(current_user))


@bp.route("/refresh", methods=["POST"])
@login_required
@limiter.limit("20 per hour")
def refresh():
    if latest_evaluation() is None and not completed_sessions():
        flash("Complete a resume analysis or a mock interview first.", "warning")
        return redirect(url_for("career.index"))
    sync_recommendations(current_user, build_recommendations(collect_profile(current_user)))
    flash("Recommendations refreshed from your latest results. Items you completed were kept.", "success")
    return redirect(url_for("career.index"))


@bp.route("/<int:rec_id>/toggle", methods=["POST"])
@login_required
def toggle(rec_id):
    rec = get_owned_or_404(CareerRecommendation, rec_id)
    rec.is_completed = not rec.is_completed
    rec.completed_at = utcnow() if rec.is_completed else None
    db.session.commit()
    return redirect(url_for("career.index") + f"#rec-{rec.id}")
