"""Module 5: career & learning recommendations built from the other modules' results."""
from collections import defaultdict
from datetime import timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db, limiter
from ..forms import EmptyForm, PreparationPlanForm
from ..models import (AnswerEvaluation, CareerRecommendation, InterviewAnswer, InterviewQuestion, InterviewSession,
                      PreparationPlan, PreparationTask, utcnow)
from ..services.career_recommender import CATEGORY_LABELS, PRIORITY_ORDER, build_recommendations, build_roadmap
from ..services.github_portfolio import GitHubPortfolioError, analyze_public_portfolio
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


def _plan_tasks(profile, duration_days, daily_minutes):
    """Build a modest schedule from saved skill-gap/interview evidence and existing next steps."""
    pool = []
    for missing in profile.get("missing", [])[:6]:
        pool.append(("skill", f"Study {missing['skill']}",
                     missing.get("learning_topic") or f"Review the fundamentals of {missing['skill']}.",
                     f"skill:{missing['skill'].lower()}"))
        if missing.get("practice_idea"):
            pool.append(("practice", f"Practise {missing['skill']}", missing["practice_idea"],
                         f"practice:{missing['skill'].lower()}"))
    for weak in (profile.get("interview") or {}).get("weak_topics", [])[:5]:
        missing = ", ".join((weak.get("missing") or [])[:3])
        pool.append(("interview", f"Practise {weak['topic']}",
                     f"Your recent average was {weak['avg']}/10. Review the topic and answer a fresh question." +
                     (f" Revisit: {missing}." if missing else ""), f"topic:{weak['topic'].lower()}"))
    if profile.get("ats"):
        pool.append(("resume", "Review your resume against the target role",
                     "Check the saved ATS explanation and only add evidence for skills you genuinely have.", "resume:review"))
    if profile.get("interview"):
        pool.append(("interview", "Complete a focused mock interview",
                     "Choose the weakest topic from your saved results and review the question feedback.", "interview:mock"))
    if not pool:
        pool.append(("foundation", "Set up your preparation baseline",
                     "Upload a resume and complete a job-description analysis to personalize future activities.", "baseline"))

    tasks = []
    daily_slots = max(1, min(2, daily_minutes // 30))
    for day in range(1, duration_days + 1):
        for slot in range(daily_slots):
            category, title, detail, source = pool[((day - 1) * daily_slots + slot) % len(pool)]
            key = f"d{day}:{slot}:{source}"
            tasks.append(PreparationTask(day_number=day, category=category, title=title, detail=detail,
                                         minutes=max(10, daily_minutes // daily_slots), source_key=key))
    return tasks


@bp.route("/plan", methods=["GET", "POST"])
@login_required
def plan():
    form = PreparationPlanForm()
    if current_user.target_role and request.method == "GET":
        form.target_role.data = current_user.target_role
    plans = PreparationPlan.query.filter_by(user_id=current_user.id).order_by(PreparationPlan.created_at.desc()).limit(20).all()
    if form.validate_on_submit():
        profile = collect_profile(current_user)
        if not profile.get("ats") and not profile.get("interview"):
            flash("Complete a resume analysis or mock interview first so the schedule uses real preparation evidence.", "warning")
            return redirect(url_for("career.plan"))
        row = PreparationPlan(user_id=current_user.id, target_role=form.target_role.data.strip(),
                              target_date=form.target_date.data, duration_days=form.duration_days.data,
                              daily_minutes=form.daily_minutes.data, difficulty=form.difficulty.data)
        row.tasks = _plan_tasks(profile, row.duration_days, row.daily_minutes)
        db.session.add(row)
        db.session.commit()
        flash("Preparation plan created from your saved skill and interview results.", "success")
        return redirect(url_for("career.plan", plan_id=row.id))
    selected_id = request.args.get("plan_id", type=int)
    selected = next((p for p in plans if p.id == selected_id), plans[0] if plans else None)
    progress = (sum(t.is_completed for t in selected.tasks) / len(selected.tasks) * 100) if selected and selected.tasks else 0
    return render_template("career/plan.html", form=form, plans=plans, selected=selected, progress=progress)


@bp.post("/plan/<int:plan_id>/task/<int:task_id>/toggle")
@login_required
def toggle_plan_task(plan_id, task_id):
    plan_row = PreparationPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    task = next((item for item in plan_row.tasks if item.id == task_id), None)
    if task is None:
        abort(404)
    task.is_completed = not task.is_completed
    task.completed_at = utcnow() if task.is_completed else None
    db.session.commit()
    return redirect(url_for("career.plan", plan_id=plan_id) + f"#task-{task.id}")


@bp.post("/plan/<int:plan_id>/task/<int:task_id>/reschedule")
@login_required
def reschedule_plan_task(plan_id, task_id):
    plan_row = PreparationPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    task = next((item for item in plan_row.tasks if item.id == task_id), None)
    if task is None:
        abort(404)
    day = request.form.get("day", type=int)
    if day is None or not 1 <= day <= plan_row.duration_days:
        abort(400)
    task.day_number = day
    db.session.commit()
    flash("Task moved to the selected day. Completion history was preserved.", "info")
    return redirect(url_for("career.plan", plan_id=plan_id) + f"#task-{task.id}")


@bp.route("/portfolio", methods=["GET", "POST"])
@login_required
@limiter.limit("3 per hour", methods=["POST"])
def portfolio():
    username = (request.form.get("username") or "").strip()[:39] if request.method == "POST" else ""
    result, error = None, None
    if request.method == "POST":
        try:
            result = analyze_public_portfolio(username)
            resume = latest_resume()
            owned = set(flat_skills(resume.analysis.skills)) if resume and resume.analysis else set()
            languages = {name.casefold() for name, _count in result["languages"]}
            result["resume_alignment"] = sorted(owned & languages)
        except GitHubPortfolioError as exc:
            error = str(exc)
    return render_template("career/portfolio.html", result=result, error=error, username=username)
