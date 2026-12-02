"""Regression coverage for additional resume formats and safe extraction metadata."""
import pytest

from app.models import Resume
from app.services.resume_parser import ResumeParseError, _decode_text, validate_upload_bytes
from tests.helpers import upload


@pytest.mark.parametrize(("data", "expected"), [
    (b"\xef\xbb\xbfName\r\nSkills", "Name\nSkills"),
    ("Name\nSkills".encode("utf-16"), "Name\nSkills"),
    ("Jos\u00e9 Developer".encode("cp1252"), "Jos\u00e9 Developer"),
])
def test_text_file_encodings(data, expected):
    assert _decode_text(data) == expected


def test_text_rejects_binary():
    with pytest.raises(ResumeParseError):
        _decode_text(b"\xff\x00\x01\x02\x03")


def test_image_signatures_are_checked():
    with pytest.raises(ResumeParseError, match="valid JPEG"):
        validate_upload_bytes(b"not an image", "jpg")
    with pytest.raises(ResumeParseError, match="valid PNG"):
        validate_upload_bytes(b"not an image", "png")


def test_txt_upload_preserves_original_and_extraction(logged_in):
    text = ("Taylor Example\ntaylor@example.com\nSkills\nPython SQL\nEducation\nBSc Computer Science\n" * 10).encode()
    response = upload(logged_in, data=text, filename="resume.TXT")
    assert response.status_code == 302
    resume = Resume.query.one()
    assert resume.raw_text == resume.extracted_text
    assert resume.extraction_method == "text"
    assert resume.extraction_warnings


def test_missing_legacy_converter_is_actionable(tmp_path, monkeypatch):
    from app.services.resume_parser import _extract_legacy_doc
    monkeypatch.setattr("app.services.resume_parser.shutil.which", lambda _: None)
    monkeypatch.delenv("LIBREOFFICE_PATH", raising=False)
    path = tmp_path / "legacy.doc"
    path.write_bytes(bytes.fromhex("D0CF11E0A1B11AE1") + b"0" * 20)
    with pytest.raises(ResumeParseError, match="LibreOffice"):
        _extract_legacy_doc(str(path))
