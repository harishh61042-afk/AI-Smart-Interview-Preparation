"""Module 2: resume upload, parsing, ATS evaluation and improvement suggestions."""
import logging
import os

from flask import Blueprint, Response, abort, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from ..extensions import db, limiter
from ..forms import AnalyzeForm, EmptyForm, ResumeUploadForm
from ..models import utcnow, ATSEvaluation, Resume, ResumeAnalysis, ResumeSuggestion, SkillGapAnalysis, SkillGapItem
from ..services import ai_provider
from ..services.ats_scorer import score_label, score_resume
from ..services import ocr as ocr_service
from ..services.report_pdf import build_ats_pdf
from ..services.resume_parser import (ResumeParseError, analyze_resume, assess_parse_quality, extract_text_meta,
                                      validate_upload_bytes)
from ..services.resume_suggestions import ai_rewrite_suggestions, generate_suggestions
from ..services.skill_analyzer import analyze_skill_gap, with_soft_skills
from ..utils import (active_resumes, get_owned_or_404, latest_evaluation, new_stored_filename, remove_file, upload_path)

log = logging.getLogger(__name__)
bp = Blueprint("resume", __name__)


# ------------------------------------------------------------------------ upload
@bp.route("/resume/upload", methods=["GET", "POST"])
@login_required
@limiter.limit("30 per hour", methods=["POST"])
def upload():
    form = ResumeUploadForm()
    if request.method == "POST" and form.validate_on_submit():
        file = request.files.get("resume")
        resume = _save_and_parse(file)
        if resume:
            flash("Resume uploaded and analysed. Now enter a target job to get your ATS score.", "success")
            return redirect(url_for("resume.view", resume_id=resume.id))
    ocr_ok, ocr_hint = _ocr_state()
    return render_template("resume/upload.html", form=form, resumes=active_resumes(), del_form=EmptyForm(),
                           ocr_ok=ocr_ok, ocr_hint=ocr_hint)


def _ocr_options():
    cfg = current_app.config
    return {"enabled": cfg.get("OCR_ENABLED", False), "cmd": cfg.get("TESSERACT_CMD", ""), "lang": cfg.get("OCR_LANG", "eng"),
            "max_pages": cfg.get("OCR_MAX_PAGES", 4), "dpi": cfg.get("OCR_DPI", 200)}


def _ocr_state():
    """(is OCR usable right now?, what to install if not) - shown on the upload page."""
    opts = _ocr_options()
    if not opts["enabled"]:
        return False, "OCR is switched off (OCR_ENABLED=false)."
    return ocr_service.ocr_status(opts["cmd"])


def _save_and_parse(file):
    """Validate, store and parse an uploaded resume. Returns a Resume or None (after flashing why)."""
    if not file or not file.filename:
        flash("Please choose a PDF or DOCX file to upload.", "danger")
        return None
    original = secure_filename(file.filename) or "resume"
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else ""
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        flash("Unsupported file type. Only PDF and DOCX resumes are accepted.", "danger")
        return None
    data = file.read()
    if len(data) > current_app.config["MAX_CONTENT_LENGTH"]:
        flash("That file is too large. The maximum size is 5 MB.", "danger")
        return None
    stored = new_stored_filename(ext)
    path = upload_path(stored)
    try:
        validate_upload_bytes(data, ext)
        with open(path, "wb") as fh:  # stored under a random name, never executed
            fh.write(data)
        text, meta = extract_text_meta(path, ext, _ocr_options())
        info = analyze_resume(text)
    except ResumeParseError as exc:
        remove_file(stored)
        flash(str(exc), "danger")
        return None
    except Exception:  # unexpected parser failure: never leave the file behind
        remove_file(stored)
        log.exception("Resume parsing failed")
        flash("Something went wrong while reading this resume. Please try another file.", "danger")
        return None

    last = Resume.query.filter_by(user_id=current_user.id).order_by(Resume.version.desc()).first()
    resume = Resume(user_id=current_user.id, original_filename=original[:255], stored_filename=stored, file_type=ext,
                    file_size=len(data), raw_text=text, version=(last.version + 1) if last else 1)
    resume.analysis = ResumeAnalysis(**{k: info[k] for k in (
        "candidate_name", "email", "phone", "word_count", "sections", "education", "experience", "projects",
        "certifications", "skills", "soft_skills", "keywords", "format_checks")})
    db.session.add(resume)
    db.session.commit()
    if meta["ocr_used"]:
        flash("This was a scanned PDF, so the text was read with OCR. OCR can make small mistakes - check the extracted "
              "text preview. A text-based PDF or DOCX gives the most accurate results.", "info")
    quality = assess_parse_quality(info["sections"], info["skills"], info["word_count"])
    if quality["level"] != "ok":
        flash("This file may not have been read properly (or may not be a resume). Check the extracted text on the next "
              "page, and re-upload a better copy if it looks wrong.", "warning")
    return resume


# ------------------------------------------------------------------- resume pages
@bp.route("/resume/<int:resume_id>")
@login_required
def view(resume_id):
    resume = get_owned_or_404(Resume, resume_id)
    if resume.is_deleted:
        flash("This resume was deleted. Its past analyses are kept in your history.", "info")
        return redirect(url_for("resume.upload"))
    last = latest_evaluation()
    form = AnalyzeForm()
    if last:  # reuse the previous target job so the user does not retype it
        form.job_title.data, form.company.data, form.job_description.data = last.job_title, last.company, last.job_description
    elif current_user.target_role:
        form.job_title.data = current_user.target_role
    return render_template("resume/analysis.html", form=form, **_analysis_context(resume))


def _analysis_context(resume):
    """Everything resume/analysis.html needs, so view() and a failed evaluate() show the same page."""
    a = resume.analysis
    evaluations = (ATSEvaluation.query.filter_by(user_id=current_user.id, resume_id=resume.id)
                   .order_by(ATSEvaluation.created_at.desc()).all())
    quality = assess_parse_quality(a.sections, a.skills, a.word_count) if a else {"level": "ok", "problems": []}
    return dict(resume=resume, a=a, evaluations=evaluations, del_form=EmptyForm(), preview=(resume.raw_text or "")[:3500],
                quality=quality, can_preview=(resume.file_type == "pdf"))


@bp.route("/resume/<int:resume_id>/file")
@login_required
def original_file(resume_id):
    """Show the file the user uploaded (PDF opens in the browser, DOCX downloads). Owner only."""
    resume = get_owned_or_404(Resume, resume_id)
    path = upload_path(resume.stored_filename) if not resume.is_deleted else None
    if not path or not os.path.exists(path):
        abort(404)
    is_pdf = resume.file_type == "pdf"
    resp = send_file(path, mimetype="application/pdf" if is_pdf else
                     "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                     as_attachment=not is_pdf, download_name=resume.original_filename, conditional=True)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "private, no-store"
    return resp


@bp.route("/resume/<int:resume_id>/delete", methods=["POST"])
@login_required
def delete(resume_id):
    """Retention policy: remove the file, text and parsed profile; keep ATS/skill/interview history."""
    resume = get_owned_or_404(Resume, resume_id)
    if not resume.is_deleted:
        for ev in ATSEvaluation.query.filter_by(resume_id=resume.id):
            ev.resume_label = ev.resume_label or f"{resume.original_filename} (v{resume.version})"
        remove_file(resume.stored_filename)
        resume.raw_text = None
        resume.deleted_at = utcnow()
        if resume.analysis:
            db.session.delete(resume.analysis)
        db.session.commit()
    flash("Resume deleted. Your earlier ATS results were kept in your history.", "info")
    return redirect(url_for("resume.upload"))


# ------------------------------------------------------------------ ATS evaluation
@bp.route("/resume/<int:resume_id>/evaluate", methods=["POST"])
@login_required
@limiter.limit("30 per hour")
def evaluate(resume_id):
    resume = get_owned_or_404(Resume, resume_id)
    if resume.is_deleted or not resume.raw_text:
        flash("This resume is no longer available. Please upload it again.", "danger")
        return redirect(url_for("resume.upload"))
    form = AnalyzeForm()
    if not form.validate_on_submit():
        flash("Please fix the highlighted problems and try again.", "danger")
        return render_template("resume/analysis.html", form=form, **_analysis_context(resume)), 400

    jd = form.job_description.data.strip()
    title = form.job_title.data.strip()
    info = {"sections": resume.analysis.sections, "email": resume.analysis.email, "skills": resume.analysis.skills,
            "format_checks": resume.analysis.format_checks, "projects": resume.analysis.projects}
    ats = score_resume(resume.raw_text, info, jd, current_app.config["ATS_WEIGHTS"])
    cats = ats["categories"]
    ev = ATSEvaluation(
        user_id=current_user.id, resume_id=resume.id, resume_label=f"{resume.original_filename} (v{resume.version})",
        job_title=title, company=(form.company.data or "").strip() or None, job_description=jd,
        overall_score=ats["overall"], keyword_score=cats["keyword_coverage"], section_score=cats["section_completeness"],
        format_score=cats["formatting"], skills_score=cats["skills_experience"], cosine_similarity=ats["cosine"],
        matched_keywords=ats["matched_keywords"], missing_keywords=ats["missing_keywords"], explanation=ats["explanation"],
        missing_sections=ats["missing_sections"], weights=ats["weights"])
    db.session.add(ev)
    db.session.flush()

    gap = analyze_skill_gap(with_soft_skills(resume.analysis.skills, resume.analysis.soft_skills), jd, title)
    sg = SkillGapAnalysis(user_id=current_user.id, evaluation_id=ev.id, job_title=title, required_count=gap["required_count"],
                          matched_count=gap["matched_count"], coverage_pct=gap["coverage_pct"], gap_pct=gap["gap_pct"],
                          message=gap["message"])
    for it in gap["items"]:
        sg.items.append(SkillGapItem(**{k: it[k] for k in ("skill", "category", "status", "priority", "reason", "learning_topic",
                                                            "practice_idea", "related_to", "mentions")}))
    db.session.add(sg)

    suggestions = generate_suggestions(resume.raw_text, info, ats, jd)
    if ai_provider.is_ai_enabled():
        try:
            suggestions += ai_rewrite_suggestions(resume.raw_text, jd, title)
        except ai_provider.AIError as exc:
            flash(f"AI wording suggestions were unavailable ({exc}). Local suggestions are shown instead.", "warning")
    for s in suggestions:
        db.session.add(ResumeSuggestion(evaluation_id=ev.id, **s))
    db.session.commit()
    flash("Analysis complete. Review your ATS score, skill gaps and suggestions below.", "success")
    return redirect(url_for("resume.ats_report", eval_id=ev.id))


@bp.route("/ats/<int:eval_id>")
@login_required
def ats_report(eval_id):
    ev = get_owned_or_404(ATSEvaluation, eval_id)
    cats = [("Keyword coverage", ev.keyword_score, ev.weights.get("keyword_coverage", .4)),
            ("Section completeness", ev.section_score, ev.weights.get("section_completeness", .25)),
            ("Formatting & parsing", ev.format_score, ev.weights.get("formatting", .15)),
            ("Skills & experience", ev.skills_score, ev.weights.get("skills_experience", .2))]
    return render_template("resume/ats_report.html", ev=ev, cats=cats, label=score_label(ev.overall_score))


@bp.route("/ats/<int:eval_id>/suggestions")
@login_required
def suggestions(eval_id):
    ev = get_owned_or_404(ATSEvaluation, eval_id)
    grouped = {}
    for s in ev.suggestions:
        grouped.setdefault(s.category, []).append(s)
    return render_template("resume/suggestions.html", ev=ev, grouped=grouped)


@bp.route("/ats/<int:eval_id>/download")
@login_required
def download(eval_id):
    ev = get_owned_or_404(ATSEvaluation, eval_id)
    lines = [f"ATS ANALYSIS REPORT (estimate for practice - not an official ATS result)", "=" * 64,
             f"Resume: {ev.resume_label or 'n/a'}", f"Target role: {ev.job_title}" + (f" at {ev.company}" if ev.company else ""),
             f"Date: {ev.created_at:%d %b %Y %H:%M} UTC", "", f"OVERALL SCORE: {ev.overall_score:.1f} / 100", "",
             "Category scores:", f"  Keyword coverage      : {ev.keyword_score:.1f}", f"  Section completeness  : {ev.section_score:.1f}",
             f"  Formatting & parsing  : {ev.format_score:.1f}", f"  Skills & experience   : {ev.skills_score:.1f}",
             f"  TF-IDF cosine similarity: {ev.cosine_similarity:.3f}", "", "Why this score:"]
    lines += [f"  - {e}" for e in ev.explanation]
    lines += ["", "Matched keywords: " + (", ".join(ev.matched_keywords) or "none"), "Missing keywords: " + (", ".join(ev.missing_keywords) or "none"), ""]
    if ev.skill_gap:
        g = ev.skill_gap
        lines.append("Skill gap: " + (f"coverage {g.coverage_pct}% / gap {g.gap_pct}%" if g.coverage_pct is not None else (g.message or "n/a")))
        for it in g.items:
            if it.status != "matched":
                lines.append(f"  - [{it.priority}] {it.skill} ({it.status}): {it.learning_topic or ''}")
    lines += ["", "Suggestions (verify before using; never add skills you do not have):"]
    for s in ev.suggestions:
        lines.append(f"  * {s.title}" + (" [AI]" if s.is_ai else ""))
        if s.detail:
            lines.append(f"      {s.detail}")
        if s.original_text:
            lines.append(f"      Original : {s.original_text}")
        if s.suggested_text:
            lines.append(f"      Suggested: {s.suggested_text}")
    return Response("\n".join(lines), mimetype="text/plain",
                    headers={"Content-Disposition": f"attachment; filename=ats-report-{ev.id}.txt"})


@bp.route("/ats/<int:eval_id>/download.pdf")
@login_required
def download_pdf(eval_id):
    ev = get_owned_or_404(ATSEvaluation, eval_id)
    pdf = build_ats_pdf(ev, score_label(ev.overall_score))
    return Response(pdf, mimetype="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename=ats-report-{ev.id}.pdf",
                             "X-Content-Type-Options": "nosniff"})


@bp.route("/ats/compare")
@login_required
def compare():
    evals = ATSEvaluation.query.filter_by(user_id=current_user.id).order_by(ATSEvaluation.created_at.desc()).all()
    a = b = None
    a_id, b_id = request.args.get("a", type=int), request.args.get("b", type=int)
    if a_id and b_id:
        a, b = get_owned_or_404(ATSEvaluation, a_id), get_owned_or_404(ATSEvaluation, b_id)
    elif len(evals) >= 2:
        a, b = evals[1], evals[0]  # previous vs latest by default
    return render_template("resume/compare.html", evals=evals, a=a, b=b)
