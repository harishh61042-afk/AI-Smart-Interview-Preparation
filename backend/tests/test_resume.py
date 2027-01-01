"""Resume upload validation, parsing and the evaluate flow."""
import io
import os

import pytest

from app.models import ATSEvaluation, Resume, ResumeAnalysis, ResumeSuggestion, SkillGapAnalysis
from app.services.resume_parser import (ResumeParseError, analyze_resume, extract_text, validate_upload_bytes)
from tests.helpers import evaluate, make_docx, make_pdf, upload, upload_resume
from tests.sample_data import RESUME_TEXT


# ------------------------------------------------------------- parsing (no database)
def test_analyze_resume_extracts_real_details_only():
    info = analyze_resume(RESUME_TEXT)
    assert info["candidate_name"] == "Priya Sharma"
    assert info["email"] == "priya.sharma@example.com" and "98765" in info["phone"]
    assert {"education", "skills", "projects", "experience", "certifications"} <= set(info["sections"])
    assert "Python" in info["skills"]["Programming Languages"]
    assert "Library Management System" in info["projects"]


def test_nothing_is_invented_for_an_empty_resume():
    info = analyze_resume("Just a few random words without any structure at all.")
    assert info["email"] is None and info["phone"] is None
    assert info["skills"] == {} and info["education"] == [] and info["projects"] == []


def test_docx_text_extraction(tmp_path):
    path = tmp_path / "r.docx"
    path.write_bytes(make_docx())
    assert "Python" in extract_text(str(path), "docx")


def test_pdf_text_extraction(tmp_path):
    pytest.importorskip("fitz")
    path = tmp_path / "r.pdf"
    path.write_bytes(make_pdf())
    assert "Priya Sharma" in extract_text(str(path), "pdf")


def test_scanned_pdf_gets_a_clear_ocr_message(tmp_path):
    fitz = pytest.importorskip("fitz")
    doc = fitz.open()
    doc.new_page()
    path = tmp_path / "scan.pdf"
    doc.save(str(path))
    with pytest.raises(ResumeParseError, match="OCR"):
        extract_text(str(path), "pdf")


def test_content_validation():
    with pytest.raises(ResumeParseError):
        validate_upload_bytes(b"", "pdf")
    with pytest.raises(ResumeParseError):
        validate_upload_bytes(b"MZ not a pdf", "pdf")
    with pytest.raises(ResumeParseError):
        validate_upload_bytes(b"plain text", "docx")
    validate_upload_bytes(b"%PDF-1.7 ...", "pdf")


# ------------------------------------------------------------------ upload route
def test_upload_requires_login(client):
    assert client.get("/resume/upload").status_code == 302
    assert upload(client).status_code == 302 and Resume.query.count() == 0


def test_valid_docx_upload_is_stored_and_analysed(logged_in, app):
    resp = upload(logged_in, filename="../../evil name.docx")
    assert resp.status_code == 302
    resume = Resume.query.one()
    assert resume.stored_filename != "evil name.docx" and ".." not in resume.stored_filename
    assert os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], resume.stored_filename))
    assert resume.analysis.candidate_name == "Priya Sharma" and resume.version == 1
    assert logged_in.get(f"/resume/{resume.id}").status_code == 200


def test_new_upload_creates_new_version(logged_in):
    upload(logged_in)
    upload(logged_in)
    assert sorted(r.version for r in Resume.query.all()) == [1, 2]


@pytest.mark.parametrize("name,data", [("script.exe", b"MZ" + b"0" * 100),
                                       ("empty.docx", b""), ("fake.pdf", b"this is not a pdf" * 10), ("fake.docx", b"not a zip file" * 10)])
def test_invalid_files_are_rejected(logged_in, name, data):
    resp = upload(logged_in, data=data, filename=name)
    assert resp.status_code == 200 and Resume.query.count() == 0


def test_oversized_file_is_rejected(logged_in, app):
    app.config["MAX_CONTENT_LENGTH"] = 2000
    resp = logged_in.post("/resume/upload", data={"resume": (io.BytesIO(make_docx()), "big.docx")},
                          content_type="multipart/form-data", follow_redirects=True)
    assert b"too large" in resp.data and Resume.query.count() == 0


# -------------------------------------------------------------- evaluate flow
def test_evaluate_creates_ats_skill_gap_and_suggestions(logged_in):
    rid = upload_resume(logged_in)
    resp = evaluate(logged_in, rid)
    assert resp.status_code == 302
    ev = ATSEvaluation.query.one()
    assert 0 <= ev.overall_score <= 100 and ev.job_title == "Python Developer" and ev.company == "Example Corp"
    gap = SkillGapAnalysis.query.one()
    assert gap.evaluation_id == ev.id and gap.items and gap.coverage_pct is not None
    assert ResumeSuggestion.query.filter_by(evaluation_id=ev.id).count() > 0
    assert logged_in.get(f"/ats/{ev.id}").status_code == 200
    assert logged_in.get(f"/ats/{ev.id}/suggestions").status_code == 200
    assert logged_in.get(f"/skills/{gap.id}").status_code == 200
    assert logged_in.get("/skills/", follow_redirects=True).status_code == 200
    report = logged_in.get(f"/ats/{ev.id}/download")
    assert report.mimetype == "text/plain" and b"OVERALL SCORE" in report.data and b"not an official ATS" in report.data


def test_short_job_description_is_rejected(logged_in):
    rid = upload_resume(logged_in)
    assert evaluate(logged_in, rid, jd="too short").status_code == 400
    assert ATSEvaluation.query.count() == 0


def test_evaluate_without_title_or_jd_uses_current_resume(logged_in):
    rid = upload_resume(logged_in)
    resp = evaluate(logged_in, rid, title="", company="", jd="")
    assert resp.status_code == 302
    ev = ATSEvaluation.query.one()
    assert ev.job_description == ""
    assert ev.job_title
    assert 0 < ev.overall_score <= 100
    assert ev.cosine_similarity == 0.0
    assert ev.matched_keywords
    assert any("resume-only" in line.lower() for line in ev.explanation)
    gap = SkillGapAnalysis.query.one()
    assert gap.evaluation_id == ev.id
    assert gap.required_count > 0 and gap.coverage_pct is not None
    report_html = logged_in.get(f"/ats/{ev.id}")
    assert report_html.status_code == 200 and b"Resume-only check" in report_html.data
    txt = logged_in.get(f"/ats/{ev.id}/download")
    assert txt.status_code == 200 and b"Resume-only estimate" in txt.data
    pdf = logged_in.get(f"/ats/{ev.id}/download.pdf")
    assert pdf.status_code == 200 and pdf.mimetype == "application/pdf"
    assert logged_in.get(f"/skills/{gap.id}").status_code == 200


def test_evaluate_with_title_only_uses_role_benchmark(logged_in):
    rid = upload_resume(logged_in)
    resp = evaluate(logged_in, rid, title="Backend Developer", company="", jd="")
    assert resp.status_code == 302
    ev = ATSEvaluation.query.one()
    assert ev.job_title == "Backend Developer"
    assert ev.job_description == ""
    assert 0 < ev.overall_score <= 100
    gap = SkillGapAnalysis.query.one()
    assert gap.job_title == "Backend Developer" and gap.required_count > 0


def test_evaluate_with_jd_only_infers_title(logged_in):
    rid = upload_resume(logged_in)
    resp = evaluate(logged_in, rid, title="", company="")
    assert resp.status_code == 302
    ev = ATSEvaluation.query.one()
    assert ev.job_title
    assert len(ev.job_description) >= 40
    assert ev.cosine_similarity > 0.0


def test_two_evaluations_can_be_compared(logged_in):
    rid = upload_resume(logged_in)
    evaluate(logged_in, rid)
    evaluate(logged_in, rid, title="Backend Developer")
    resp = logged_in.get("/ats/compare")
    assert resp.status_code == 200 and b"Score changes" in resp.data


def test_deleting_resume_keeps_history_but_removes_file_and_text(logged_in, app):
    rid = upload_resume(logged_in)
    evaluate(logged_in, rid)
    stored = Resume.query.get(rid).stored_filename
    logged_in.post(f"/resume/{rid}/delete")
    resume = Resume.query.get(rid)
    assert resume.deleted_at is not None and resume.raw_text is None
    assert not os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], stored))
    assert ResumeAnalysis.query.count() == 0
    assert ATSEvaluation.query.count() == 1 and SkillGapAnalysis.query.count() == 1


def test_builder_downloads_pdf_and_word_without_ai_polish(logged_in):
    payload = {
        "title": "Software Engineer Resume",
        "full_name": "Priya Sharma",
        "email": "priya@example.com",
        "phone": "9876543210",
        "location": "Bengaluru",
        "target_role": "Python Developer",
        "summary": "Backend developer building reliable APIs.",
        "skills": "Python\nFlask\nSQL",
    }
    pdf = logged_in.post("/builder", data={**payload, "action": "download_pdf"})
    assert pdf.status_code == 200 and pdf.mimetype == "application/pdf"
    assert pdf.data.startswith(b"%PDF")

    docx = logged_in.post("/builder", data={**payload, "action": "download_docx"})
    assert docx.status_code == 200
    assert docx.mimetype == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert docx.data.startswith(b"PK")

    # Saved draft without AI polish can also be downloaded directly via export routes
    resp = logged_in.post("/builder", data={**payload, "action": "save"}, follow_redirects=False)
    assert resp.status_code == 302
    draft_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
    assert logged_in.get(f"/builder/{draft_id}/export/pdf").status_code == 200
    assert logged_in.get(f"/builder/{draft_id}/export/docx").status_code == 200

    # Direct fetch download endpoint works even with blank title/full_name
    direct_pdf = logged_in.post("/builder/download/pdf", data={"summary": "Quick test resume."})
    assert direct_pdf.status_code == 200 and direct_pdf.mimetype == "application/pdf"
    assert direct_pdf.data.startswith(b"%PDF")
    direct_docx = logged_in.post("/builder/download/docx", data={"summary": "Quick test resume."})
    assert direct_docx.status_code == 200
    assert direct_docx.mimetype == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert direct_docx.data.startswith(b"PK")
