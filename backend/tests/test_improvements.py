"""Heading detection, parse-quality warning, OCR hooks, original-file preview and the PDF report."""
import pytest

from app.models import Resume
from app.services import ocr as ocr_service
from app.services.resume_parser import (ResumeParseError, analyze_resume, assess_parse_quality, extract_text,
                                        extract_text_meta, _heading_of)
from tests.helpers import full_analysis, make_pdf, upload, upload_resume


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
    try:
        font = ImageFont.truetype("arial.ttf", 40)
    except OSError:
        font = ImageFont.load_default(size=40)
    for i, line in enumerate(["PRIYA SHARMA", "priya.sharma@example.com", "EDUCATION",
                              "B.Tech Computer Science 2026", "SKILLS", "Python Flask SQL Git"]):
        draw.text((80, 60 + i * 90), line, fill="black", font=font)
    png = tmp_path / "scan.png"
    img.save(png)
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(fitz.Rect(0, 0, 595, 842), filename=str(png))      # image only: no text layer
    pdf = tmp_path / "scan.pdf"
    doc.save(str(pdf))
    opts = {"enabled": True, "cmd": "", "lang": "eng", "max_pages": 2, "dpi": 200}
    text, meta = extract_text_meta(str(pdf), "pdf", opts)
    assert meta["ocr_used"] is True and "priya.sharma@example.com" in text.lower()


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
    resp = logged_in.post(f"/resume/{rid}/evaluate", data={"job_title": "", "job_description": ""})
    assert resp.status_code == 400 and b"No analysis yet" not in resp.data
