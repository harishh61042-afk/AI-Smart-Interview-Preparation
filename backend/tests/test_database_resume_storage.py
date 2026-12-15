from pathlib import Path

from app import create_app
from app.extensions import db
from app.migrations import initialize_schema
from app.models import Resume, ResumeFile, ResumeStorageUsage
from config import TestConfig
from tests.helpers import PASSWORD, login, register, upload


RESUME_TEXT = b"Example Candidate\nSummary\nI build web applications.\nSkills\nPython, Flask, SQL.\n"


def test_private_resume_survives_application_restart(tmp_path):
    class Settings(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{(tmp_path / 'persist.db').as_posix()}"
        UPLOAD_FOLDER = str(tmp_path / "temporary-uploads")
        RESUME_STORAGE = "database"

    def start():
        application = create_app(Settings)
        with application.app_context():
            initialize_schema(db)
        return application

    first = start()
    client = first.test_client()
    register(client)
    assert upload(client, RESUME_TEXT, "synthetic.txt").status_code == 302
    with first.app_context():
        resume_id = Resume.query.one().id
        assert ResumeStorageUsage.query.one().used_bytes == len(RESUME_TEXT)
        assert not list(Path(first.config["UPLOAD_FOLDER"]).iterdir())
        db.engine.dispose()

    second = start()
    client = second.test_client()
    login(client)
    path = f"/resume/{resume_id}/file"
    response = client.get(path)
    assert response.data == RESUME_TEXT
    assert response.headers["Cache-Control"] == "private, no-store"
    other = second.test_client()
    register(other, email="other@example.com")
    assert other.get(path).status_code == 404
    assert client.post("/profile/delete", data={"password": PASSWORD}).status_code == 302
    with second.app_context():
        assert ResumeFile.query.count() == 0
        assert ResumeStorageUsage.query.one().used_bytes == 0


def test_storage_quota_rejection_and_soft_delete_are_atomic(app, logged_in):
    app.config.update(RESUME_STORAGE="database", RESUME_STORAGE_BUDGET=len(RESUME_TEXT))
    initialize_schema(db)

    assert upload(logged_in, RESUME_TEXT, "one.txt").status_code == 302
    resume_id = Resume.query.one().id
    rejected = upload(logged_in, RESUME_TEXT, "two.txt")
    assert rejected.status_code == 200
    assert b"Resume storage is full" in rejected.data
    assert Resume.query.count() == ResumeFile.query.count() == 1
    assert ResumeStorageUsage.query.one().used_bytes == len(RESUME_TEXT)

    assert logged_in.post(f"/resume/{resume_id}/delete").status_code == 302
    assert Resume.query.count() == 1
    assert ResumeFile.query.count() == 0
    assert ResumeStorageUsage.query.one().used_bytes == 0
    assert upload(logged_in, RESUME_TEXT, "two.txt").status_code == 302


def test_parser_failure_does_not_leave_original_or_temp_files(app, logged_in, monkeypatch):
    app.config["RESUME_STORAGE"] = "database"
    initialize_schema(db)

    def fail(path, *_args):
        assert Path(path).is_file()
        raise ValueError("synthetic parser failure")

    monkeypatch.setattr("app.resume.routes.extract_text_meta", fail)
    assert upload(logged_in, RESUME_TEXT, "sample.txt").status_code == 200
    assert Resume.query.count() == ResumeFile.query.count() == 0
    assert ResumeStorageUsage.query.one().used_bytes == 0
    assert not list(Path(app.config["UPLOAD_FOLDER"]).iterdir())
