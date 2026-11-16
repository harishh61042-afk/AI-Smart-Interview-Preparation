"""Module 4: mock interview of multiple-choice AND written-answer questions - setup, question flow, answer checking,
AI feedback on written answers, reports and review.

Security rules enforced here:
  * every interview is loaded with get_owned_or_404(), so another user's id is a 404;
  * the browser only sends the POSITION of the chosen option (0-3); the correct answer is read from the database
    and the browser can never submit a "correct" flag or a score;
  * written answers are evaluated on the server (AI provider or local rubric); the browser never sends a score, and the
    answer text is length-limited and always rendered escaped;
  * correct answers and explanations are not rendered until the question has been answered, and the full review
    page is available only after the interview is finished.
"""
import logging

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db, limiter
from ..forms import EmptyForm, InterviewConfigForm
from ..models import (AnswerEvaluation, ATSEvaluation, InterviewAnswer, InterviewQuestion, InterviewSession, Resume,
                      utcnow)
from ..services import quiz, written_evaluator
from ..services.answer_evaluator import build_interview_report   # legacy typed-answer interviews only
from ..services.interview_generator import generate_questions
from ..services.mcq_bank import ROLE_TOPICS
from ..services.skill_analyzer import flat_skills
from ..utils import active_resumes, get_owned_or_404, latest_evaluation

log = logging.getLogger(__name__)
bp = Blueprint("interview", __name__, url_prefix="/interview")


def _context_for(resume):
    """Skills / missing skills / projects / JD used to personalise questions."""
    ctx = {"resume_skills": [], "missing": [], "projects": [], "jd": "", "evaluation": None}
    if resume and resume.analysis:
        ctx["resume_skills"] = flat_skills(resume.analysis.skills)
        ctx["projects"] = resume.analysis.projects or []
    ev = None
    if resume:
        ev = (ATSEvaluation.query.filter_by(user_id=current_user.id, resume_id=resume.id)
              .order_by(ATSEvaluation.created_at.desc()).first())
    ev = ev or latest_evaluation()
    if ev:
        ctx["evaluation"], ctx["jd"] = ev, ev.job_description
        if ev.skill_gap:
            ctx["missing"] = [i.skill for i in ev.skill_gap.items if i.status in ("missing", "related")]
    return ctx


@bp.route("/", methods=["GET", "POST"])
@login_required
@limiter.limit("30 per hour", methods=["POST"])
def index():
    resumes = active_resumes()
    form = InterviewConfigForm()
    form.resume_id.choices = [(0, "No resume (role-based questions only)")] + [(r.id, f"{r.original_filename} (v{r.version})") for r in resumes]

    if request.method == "GET":
        ev = latest_evaluation()
        form.job_role.data = (ev.job_title if ev else None) or current_user.target_role or ""
        form.resume_id.data = resumes[0].id if resumes else 0
        form.num_questions.data = quiz.DEFAULT_QUESTIONS
        form.interview_type.data, form.difficulty.data, form.answer_format.data = "technical", "intermediate", "auto"
        if ev and ev.skill_gap:
            form.topics.data = ", ".join(i.skill for i in ev.skill_gap.items if i.status == "missing")[:290]

    if form.validate_on_submit():
        resume = None
        if form.resume_id.data:
            resume = get_owned_or_404(Resume, form.resume_id.data)
            if resume.is_deleted:
                resume = None
        ctx = _context_for(resume)
        topics = [t.strip() for t in (form.topics.data or "").split(",") if t.strip()][:10]
        role = form.job_role.data.strip()
        questions, mode, note = generate_questions(
            role, form.interview_type.data, form.difficulty.data, form.num_questions.data, topics,
            ctx["resume_skills"], ctx["missing"], [t for t in ((p.get("title") if isinstance(p, dict) else p) for p in ctx["projects"]) if t and isinstance(t, str)],
            ctx["jd"], answer_format=form.answer_format.data)
        if len(questions) < quiz.MIN_QUESTIONS:   # never start a short interview
            flash(f"Could not prepare at least {quiz.MIN_QUESTIONS} suitable questions for these settings. "
                  "Try a different interview type or fewer topics.", "danger")
        else:
            sess = InterviewSession(user_id=current_user.id, resume_id=resume.id if resume else None,
                                    evaluation_id=ctx["evaluation"].id if ctx["evaluation"] else None,
                                    job_role=role, interview_type=form.interview_type.data, difficulty=form.difficulty.data,
                                    num_questions=len(questions), topics=topics, mode=mode,
                                    quiz_format="mixed" if any(q["kind"] == "written" for q in questions) else "mcq")
            for pos, q in enumerate(questions, start=1):
                if q["kind"] == "written":
                    sess.questions.append(InterviewQuestion(
                        position=pos, kind="written", text=q["text"], qtype=q["qtype"],
                        difficulty=q.get("difficulty", form.difficulty.data), topic=q.get("topic"),
                        key_concepts=q.get("key_concepts") or [], expected_answer=q.get("expected_answer"), follow_up=q.get("follow_up")))
                else:
                    sess.questions.append(InterviewQuestion(
                        position=pos, kind="mcq", text=q["text"], qtype=q["qtype"], difficulty=q.get("difficulty", form.difficulty.data),
                        topic=q.get("topic"), options=q["options"], correct_index=q["correct_index"], explanation=q["explanation"]))
            db.session.add(sess)
            db.session.commit()
            if note:
                flash(note, "warning")
            return redirect(url_for("interview.take", session_id=sess.id))

    sessions = InterviewSession.query.filter_by(user_id=current_user.id).order_by(InterviewSession.created_at.desc()).limit(10).all()
    return render_template("interview/configure.html", form=form, sessions=sessions, has_resume=bool(resumes),
                           has_eval=latest_evaluation() is not None, del_form=EmptyForm(),
                           role_suggestions=sorted(r.title() for r in ROLE_TOPICS), min_q=quiz.MIN_QUESTIONS, max_q=quiz.MAX_QUESTIONS)


def _question(sess, position):
    q = next((q for q in sess.questions if q.position == position), None)
    if q is None:
        abort(404)
    return q


def _legacy_redirect(sess):
    """Interviews created before the multiple-choice update (typed answers) can be read, not continued."""
    if sess.status == "completed":
        return redirect(url_for("interview.report", session_id=sess.id))
    flash("This interview was started in the old typed-answer format and cannot be continued. "
          "Finish it to see a report, or delete it and start a multiple-choice interview.", "info")
    return redirect(url_for("interview.index"))


@bp.route("/<int:session_id>")
@login_required
def take(session_id):
    sess = get_owned_or_404(InterviewSession, session_id)
    if not sess.is_mcq:
        return _legacy_redirect(sess)
    if sess.status == "completed":
        return redirect(url_for("interview.report", session_id=sess.id))
    pos = request.args.get("q", type=int)
    if pos is None:
        pending = next((q for q in sess.questions if q.answer is None), None)
        if pending is None:
            return redirect(url_for("interview.report", session_id=sess.id))
        pos = pending.position
    question = _question(sess, pos)
    if question.answer is not None:      # already answered: show the result, never the question form again
        return redirect(url_for("interview.feedback", session_id=sess.id, position=pos))
    results = {x.position: (x.answer.is_correct if x.answer else None) for x in sess.questions}
    return render_template("interview/session.html", sess=sess, q=question, results=results, total=len(sess.questions),
                           done=sess.answered_count, letters=quiz.LETTERS)


@bp.route("/<int:session_id>/answer/<int:position>", methods=["POST"])
@login_required
@limiter.limit("300 per hour")
def answer(session_id, position):
    sess = get_owned_or_404(InterviewSession, session_id)
    if not sess.is_mcq:
        return _legacy_redirect(sess)
    question = _question(sess, position)
    if sess.status == "completed":
        flash("This interview is already completed.", "info")
        return redirect(url_for("interview.report", session_id=sess.id))
    if question.answer is not None:      # duplicate submission (double-click / back button)
        flash("You already answered this question. Here is your result.", "info")
        return redirect(url_for("interview.feedback", session_id=sess.id, position=position))

    if question.is_written:
        return _answer_written(sess, question)

    options = question.options or []
    values = request.form.getlist("choice")
    choice = quiz.parse_choice(values[0], len(options)) if len(values) == 1 else None
    if choice is None:
        flash("Please select exactly one answer before submitting.", "danger")
        return redirect(url_for("interview.take", session_id=sess.id, q=position))

    correct = quiz.grade(choice, question.correct_index)   # decided from the stored answer, never from the request
    ans = InterviewAnswer(question_id=question.id, text=options[choice], selected_index=choice, is_correct=correct)
    ans.evaluation = AnswerEvaluation(
        score=10.0 if correct else 0.0, mode="mcq", strengths=[], weaknesses=[], missing_concepts=[], follow_ups=[],
        suggestions=[question.explanation] if question.explanation else [],
        topics_to_revise=[] if correct else [question.topic or "General"])
    db.session.add(ans)
    try:
        db.session.commit()
    except Exception:  # unique constraint hit by a racing duplicate request
        db.session.rollback()
        flash("This answer was already submitted.", "info")
    return redirect(url_for("interview.feedback", session_id=sess.id, position=position))


def _answer_written(sess, question):
    """Evaluate a typed / spoken answer: relevance, completeness and communication (AI provider, else the local rubric)."""
    position = question.position
    text = written_evaluator.clean_answer(request.form.get("answer"))
    if not text:
        flash("Please type or speak your answer before submitting.", "danger")
        return redirect(url_for("interview.take", session_id=sess.id, q=position))
    if len((request.form.get("answer") or "").strip()) > written_evaluator.MAX_ANSWER_CHARS:
        flash(f"Please keep the answer under {written_evaluator.MAX_ANSWER_CHARS} characters.", "danger")
        return redirect(url_for("interview.take", session_id=sess.id, q=position))
    spec = {"text": question.text, "qtype": question.qtype, "difficulty": question.difficulty, "topic": question.topic,
            "key_concepts": question.key_concepts or [], "expected_answer": question.expected_answer, "follow_up": question.follow_up}
    ev, note = written_evaluator.evaluate_written(spec, text)     # never raises: falls back to the local rubric
    passed = ev["score"] >= written_evaluator.PASS_SCORE
    method = "voice" if request.form.get("input_method") == "voice" else "typed"
    ans = InterviewAnswer(question_id=question.id, text=text, is_correct=passed, input_method=method)
    ans.evaluation = AnswerEvaluation(
        score=ev["score"], relevance=ev["relevance"], completeness=ev["completeness"], communication=ev["communication"],
        clarity=ev["communication"], mode=str(ev.get("mode", "local"))[:10],
        strengths=ev.get("strengths") or [], weaknesses=ev.get("weaknesses") or [], missing_concepts=ev.get("missing_concepts") or [],
        suggestions=ev.get("suggestions") or [], sample_answer=ev.get("sample_answer") or "",
        topics_to_revise=ev.get("topics_to_revise") or [], follow_ups=ev.get("follow_ups") or [])
    db.session.add(ans)
    try:
        db.session.commit()
    except Exception:  # unique constraint hit by a racing duplicate request
        db.session.rollback()
        flash("This answer was already submitted.", "info")
    else:
        if note:
            flash(note, "warning")
    return redirect(url_for("interview.feedback", session_id=sess.id, position=position))


@bp.route("/<int:session_id>/feedback/<int:position>")
@login_required
def feedback(session_id, position):
    sess = get_owned_or_404(InterviewSession, session_id)
    question = _question(sess, position)
    if question.answer is None:
        return redirect(url_for("interview.take", session_id=sess.id, q=position) if sess.is_mcq else url_for("interview.index"))
    if not sess.is_mcq:                  # old typed-answer interview: read-only feedback page
        nxt = next((q for q in sess.questions if q.position > position and q.answer is None), None)
        return render_template("interview/feedback_legacy.html", sess=sess, q=question, ev=question.answer.evaluation, nxt=nxt)
    total = len(sess.questions)
    return render_template("interview/feedback.html", sess=sess, q=question, ans=question.answer, ev=question.answer.evaluation, total=total,
                           done=sess.answered_count, correct_so_far=sum(1 for x in sess.questions if x.answer and x.answer.is_correct),
                           results={x.position: (x.answer.is_correct if x.answer else None) for x in sess.questions},
                           letters=quiz.LETTERS)


def _finalize(sess):
    """Calculate the final results from the saved answers and store them with the interview."""
    rows = []
    for q in sess.questions:
        row = {"position": q.position, "topic": q.topic, "qtype": q.qtype, "difficulty": q.difficulty, "kind": q.kind,
               "answered": q.answer is not None, "correct": bool(q.answer is not None and q.answer.is_correct)}
        if q.is_written and q.answer is not None and q.answer.evaluation is not None:
            ev = q.answer.evaluation
            row.update(score=ev.score, points=ev.score / 10, relevance=ev.relevance or 0, completeness=ev.completeness or 0,
                       communication=ev.communication or 0)
        rows.append(row)
    report = quiz.build_quiz_report(rows, len(sess.questions))
    sess.report = report
    sess.avg_score, sess.score_pct = report["avg_score"], report["percentage"]
    sess.correct_count, sess.incorrect_count = report["correct"], report["incorrect"]
    sess.status, sess.completed_at = "completed", utcnow()
    db.session.commit()


def _finalize_legacy(sess):
    items = [{"topic": q.topic, "qtype": q.qtype,
              "evaluation": {"score": q.answer.evaluation.score, "relevance": q.answer.evaluation.relevance,
                             "correctness": q.answer.evaluation.correctness, "completeness": q.answer.evaluation.completeness,
                             "clarity": q.answer.evaluation.clarity, "examples": q.answer.evaluation.examples,
                             "missing_concepts": q.answer.evaluation.missing_concepts or []}}
             for q in sess.questions if q.answer is not None and q.answer.evaluation is not None]
    report = build_interview_report(items, len(sess.questions))
    sess.report, sess.avg_score = report, report["avg_score"]
    sess.status, sess.completed_at = "completed", utcnow()
    db.session.commit()


@bp.route("/<int:session_id>/finish", methods=["POST"])
@login_required
def finish(session_id):
    sess = get_owned_or_404(InterviewSession, session_id)
    if sess.status != "completed":
        if sess.answered_count == 0:
            flash("Answer at least one question before finishing the interview.", "warning")
            return redirect(url_for("interview.take", session_id=sess.id) if sess.is_mcq else url_for("interview.index"))
        (_finalize if sess.is_mcq else _finalize_legacy)(sess)
        flash("Interview completed. Here is your report.", "success")
    return redirect(url_for("interview.report", session_id=sess.id))


@bp.route("/<int:session_id>/report")
@login_required
def report(session_id):
    sess = get_owned_or_404(InterviewSession, session_id)
    if sess.status != "completed":
        if sess.answered_count == len(sess.questions) and sess.is_mcq:
            _finalize(sess)
        elif sess.answered_count == len(sess.questions):
            _finalize_legacy(sess)
        else:
            flash("Finish answering the questions (or use 'Finish interview') to see the report.", "info")
            return redirect(url_for("interview.take", session_id=sess.id) if sess.is_mcq else url_for("interview.index"))
    if not sess.is_mcq:
        return render_template("interview/report_legacy.html", sess=sess, r=sess.report)
    return render_template("interview/report.html", sess=sess, r=sess.report, letters=quiz.LETTERS, del_form=EmptyForm())


@bp.route("/<int:session_id>/review")
@login_required
def review(session_id):
    """Every question with the chosen answer, the correct answer and the explanation (finished interviews only)."""
    sess = get_owned_or_404(InterviewSession, session_id)
    if not sess.is_mcq:
        return _legacy_redirect(sess)
    if sess.status != "completed":       # reviewing early would reveal the answers of unanswered questions
        flash("The full review is available once the interview is finished.", "info")
        return redirect(url_for("interview.take", session_id=sess.id))
    return render_template("interview/review.html", sess=sess, r=sess.report, letters=quiz.LETTERS)


@bp.route("/<int:session_id>/delete", methods=["POST"])
@login_required
def delete(session_id):
    sess = get_owned_or_404(InterviewSession, session_id)
    db.session.delete(sess)
    db.session.commit()
    flash("Interview deleted.", "info")
    return redirect(url_for("interview.index"))
