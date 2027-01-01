"""Heading detection, parse-quality warning, OCR hooks, original-file preview and the PDF report."""
import pytest

from app.models import Resume
from app.services import ocr as ocr_service
from app.services.resume_parser import (ResumeParseError, analyze_resume, assess_parse_quality, extract_text,
                                        extract_text_meta, _heading_of)
from tests.helpers import full_analysis, make_pdf, upload, upload_resume
from app.services.readiness import calculate_readiness
from app.services.resume_explanations import matched_keyword_evidence
from app.services.job_providers import AdzunaProvider, JobProviderError, validate_adzuna_url
from app.services.job_providers import AdzunaProvider, JobProviderError, validate_adzuna_url


def test_readiness_indicator_omits_missing_assessments_and_normalizes_weights():
    result = calculate_readiness(80, None, 50)
    assert result["score"] == 70
    assert [part["key"] for part in result["components"]] == ["ats", "skills"]
    assert "not a probability" in result["message"]


def test_readiness_indicator_requires_two_real_assessments():
    result = calculate_readiness(90, None, None)
    assert result["score"] is None
    assert "at least two" in result["message"]


def test_resume_keyword_evidence_reports_real_extracted_line_only():
    assert matched_keyword_evidence("Summary\nPython and SQL projects\n", ["Python", "Rust"]) == [
        {"keyword": "Python", "line_number": 2, "evidence": "Python and SQL projects"}
    ]


def test_ats_report_includes_evidence_location_from_owned_resume(logged_in):
    rid, ev = full_analysis(logged_in)
    response = logged_in.get(f"/ats/{ev.id}")
    assert response.status_code == 200
    assert b"Resume evidence behind matched terms" in response.data


def test_live_job_search_is_real_provider_only_and_reports_missing_configuration(logged_in, app):
    app.config["ADZUNA_APP_ID"] = ""
    app.config["ADZUNA_APP_KEY"] = ""
    page = logged_in.get("/jobs/?q=Python+internship")
    assert page.status_code == 200
    assert b"not configured" in page.data
    assert b"Apply Now" not in page.data
    assert logged_in.get("/jobs/saved").status_code == 200


def test_adzuna_provider_normalizes_actual_api_response(monkeypatch):
    import io
    import json
    from app.services import job_providers

    payload = {"count": 1, "results": [{"id": "abc", "title": "Python intern", "created": "2026-11-29T12:00:00Z",
        "company": {"display_name": "Example"}, "location": {"display_name": "Pune"},
        "description": "Python and SQL", "redirect_url": "https://www.adzuna.in/details/abc", "salary_min": 1000}]}
    monkeypatch.setattr(job_providers, "urlopen", lambda request, timeout: io.BytesIO(json.dumps(payload).encode()))
    result = AdzunaProvider("app-id", "app-key", country="in").search("Python intern", "Pune", full_time=True)
    assert result["total"] == 1
    assert result["jobs"][0]["id"] == "abc"
    assert result["jobs"][0]["apply_url"].startswith("https://")
    assert result["jobs"][0]["salary_min"] == 1000


def test_job_provider_requires_credentials_and_validates_listing_links():
    with pytest.raises(JobProviderError, match="not configured"):
        AdzunaProvider("", "").search("developer")
    assert validate_adzuna_url("https://www.adzuna.in/details/1")
    assert validate_adzuna_url("javascript:alert(1)") is None
    assert validate_adzuna_url("https://example.com/apply") is None


def test_live_job_search_is_real_provider_only_and_reports_missing_configuration(logged_in, app):
    app.config["ADZUNA_APP_ID"] = ""
    app.config["ADZUNA_APP_KEY"] = ""
    page = logged_in.get("/jobs/?q=Python+internship")
    assert page.status_code == 200
    assert b"not configured" in page.data
    assert b"Apply Now" not in page.data
    assert logged_in.get("/jobs/saved").status_code == 200


def test_adzuna_provider_normalizes_actual_api_response(monkeypatch):
    import io
    import json
    from app.services import job_providers

    payload = {"count": 1, "results": [{"id": "abc", "title": "Python intern", "created": "2026-11-29T12:00:00Z",
        "company": {"display_name": "Example"}, "location": {"display_name": "Pune"},
        "description": "Python and SQL", "redirect_url": "https://www.adzuna.in/details/abc", "salary_min": 1000}]}
    monkeypatch.setattr(job_providers, "urlopen", lambda request, timeout: io.BytesIO(json.dumps(payload).encode()))
    result = AdzunaProvider("app-id", "app-key", country="in").search("Python intern", "Pune", full_time=True)
    assert result["total"] == 1
    assert result["jobs"][0]["id"] == "abc"
    assert result["jobs"][0]["apply_url"].startswith("https://")
    assert result["jobs"][0]["salary_min"] == 1000


def test_job_provider_requires_credentials_and_validates_listing_links():
    with pytest.raises(JobProviderError, match="not configured"):
        AdzunaProvider("", "").search("developer")
    assert validate_adzuna_url("https://www.adzuna.in/details/1")
    assert validate_adzuna_url("javascript:alert(1)") is None
    assert validate_adzuna_url("https://example.com/apply") is None


@pytest.mark.parametrize("path,heading", [
    ("/privacy", "Privacy Policy"), ("/terms", "Terms and Conditions"),
    ("/cookies", "Cookie Policy"), ("/help", "Help and FAQ"),
])
def test_public_information_pages_are_available(client, path, heading):
    response = client.get(path)
    assert response.status_code == 200
    assert heading.encode() in response.data
    assert b"Skip to main content" in response.data
    assert b"siteSearch" in response.data


def test_privacy_page_describes_external_processing_and_audio(client):
    response = client.get("/privacy")
    assert b"external AI provider" in response.data
    assert b"does not record audio" in response.data
    assert b"essential session and CSRF" in response.data


def test_configured_trusted_hosts_reject_unknown_host_header(client, app):
    app.config["TRUSTED_HOSTS"] = ["smartprep.test"]
    assert client.get("/", headers={"Host": "smartprep.test"}).status_code == 200
    rejected = client.get("/", headers={"Host": "untrusted.example"})
    assert rejected.status_code == 400
    assert b"request could not be accepted" in rejected.data


# ------------------------------------------------------------- section headings
@pytest.mark.parametrize("line,section", [
    ("Education Details", "education"), ("Technical Skills & Tools", "skills"), ("Skills & Tools", "skills"),
    ("Certifications & Achievements", "certifications"), ("Work Experience / Internships", "experience"),
    ("Courses & Certifications", "certifications"), ("EDUCATION", "education"), ("Academic Projects", "projects"),
])
def test_heading_variants_are_recognised(line, section):
    assert _heading_of(line) == section


@pytest.mark.parametrize("line", ["Software Engineering Internship", "Machine Learning Projects",
                                  "Experience in Python and SQL development", "Built a project using Flask", "Harish Kumar"])
def test_job_titles_and_sentences_are_not_headings(line):
    assert _heading_of(line) is None


def test_unknown_headings_end_the_previous_section():
    text = ("Harish Kumar\nharish@example.com\nCertifications & Achievements\nPython Certificate - S2S Academy\n"
            "Declaration\nI hereby declare that the above is true.\nLanguages\nEnglish, Hindi\n")
    info = analyze_resume(text)
    assert info["certifications"] == ["Python Certificate - S2S Academy"]
    assert "other" not in info["sections"]


# ------------------------------------------------------------- parse quality
def test_quality_flags_files_that_are_not_resumes():
    assert assess_parse_quality({}, {}, 20)["level"] == "poor"
    assert assess_parse_quality({"skills": ["x"]}, {"Programming Languages": ["Python"]}, 400)["level"] == "weak"
    good = assess_parse_quality({"education": ["x"], "skills": ["y"]}, {"Programming Languages": ["Python"]}, 400)
    assert good == {"level": "ok", "problems": []}


def test_weak_file_shows_reupload_banner(logged_in):
    from tests.helpers import make_docx
    upload(logged_in, make_docx("Certificate of achievement awarded to a student."), "certificate.docx")
    page = logged_in.get(f"/resume/{Resume.query.order_by(Resume.id.desc()).first().id}")
    assert b"Upload a better copy" in page.data


def test_good_resume_has_no_banner(logged_in):
    rid = upload_resume(logged_in)
    assert b"Upload a better copy" not in logged_in.get(f"/resume/{rid}").data


# ------------------------------------------------------------- OCR
def test_scanned_pdf_without_ocr_still_gets_a_clear_message(tmp_path):
    fitz = pytest.importorskip("fitz")
    doc = fitz.open()
    doc.new_page()
    path = tmp_path / "scan.pdf"
    doc.save(str(path))
    with pytest.raises(ResumeParseError, match="OCR"):
        extract_text(str(path), "pdf")


def test_ocr_missing_tesseract_gives_install_hint(tmp_path):
    fitz = pytest.importorskip("fitz")
    doc = fitz.open()
    doc.new_page()
    path = tmp_path / "scan.pdf"
    doc.save(str(path))
    ocr_service._status.cache_clear()
    opts = {"enabled": True, "cmd": "/definitely/not/tesseract", "lang": "eng", "max_pages": 1, "dpi": 100}
    with pytest.raises(ResumeParseError, match="Tesseract"):
        extract_text_meta(str(path), "pdf", opts)
    ocr_service._status.cache_clear()


def test_ocr_reads_a_scanned_pdf(tmp_path):
    """Only runs where PyMuPDF, Pillow, pytesseract AND the Tesseract program are installed."""
    fitz = pytest.importorskip("fitz")
    pytest.importorskip("pytesseract")
    pil = pytest.importorskip("PIL.Image")
    ok, _ = ocr_service.ocr_status()
    if not ok:
        pytest.skip("Tesseract program not installed")
    from PIL import ImageDraw, ImageFont
    img = pil.new("RGB", (1240, 700), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=40)
    for filename in ("arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"):
        try:
            font = ImageFont.truetype(filename, 40)
            break
        except OSError:
            continue
    for i, line in enumerate(["PRIYA SHARMA", "candidate@example.com", "EDUCATION",
                              "B.Tech Computer Science 2026", "SKILLS", "Python Flask SQL Git"]):
        draw.text((80, 60 + i * 90), line, fill="black", font=font)
    png = tmp_path / "scan.png"
    img.save(png)
    doc = fitz.open()
    page = doc.new_page(width=620, height=350)
    page.insert_image(page.rect, filename=str(png))      # image only: no text layer
    pdf = tmp_path / "scan.pdf"
    doc.save(str(pdf))
    opts = {"enabled": True, "cmd": "", "lang": "eng", "max_pages": 2, "dpi": 200}
    text, meta = extract_text_meta(str(pdf), "pdf", opts)
    assert meta["ocr_used"] is True and "candidate@example.com" in text.lower()


# ------------------------------------------------------------- original file + PDF report
def test_original_pdf_is_viewable_only_by_its_owner(logged_in, second_client):
    pytest.importorskip("fitz")
    upload(logged_in, make_pdf(), "resume.pdf")
    rid = Resume.query.order_by(Resume.id.desc()).first().id
    resp = logged_in.get(f"/resume/{rid}/file")
    assert resp.status_code == 200 and resp.mimetype == "application/pdf" and resp.data[:4] == b"%PDF"
    from tests.helpers import register
    register(second_client, name="Other", email="other@example.com")
    assert second_client.get(f"/resume/{rid}/file").status_code == 404


def test_ats_report_downloads_as_pdf(logged_in):
    _, ev = full_analysis(logged_in)
    resp = logged_in.get(f"/ats/{ev.id}/download.pdf")
    assert resp.status_code == 200 and resp.mimetype == "application/pdf"
    assert resp.data[:5] == b"%PDF-" and "attachment" in resp.headers["Content-Disposition"]
    assert logged_in.get(f"/ats/{ev.id}/download").status_code == 200      # the .txt version still works


def test_ats_pdf_requires_login_and_ownership(logged_in, second_client):
    _, ev = full_analysis(logged_in)
    assert second_client.get(f"/ats/{ev.id}/download.pdf").status_code in (302, 401)
    from tests.helpers import register
    register(second_client, name="Other", email="other@example.com")
    assert second_client.get(f"/ats/{ev.id}/download.pdf").status_code == 404


def test_invalid_evaluate_form_still_shows_previous_runs(logged_in):
    rid, _ = full_analysis(logged_in)
    resp = logged_in.post(f"/resume/{rid}/evaluate", data={"job_title": "x", "job_description": "too short"})
    assert resp.status_code == 400 and b"No analysis yet" not in resp.data
