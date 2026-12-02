"""Shared fixtures. Tests ALWAYS run on an in-memory SQLite database, never on your MySQL data."""
import pytest
from flask import g

from app import create_app
from app.extensions import db
from config import TestConfig


@pytest.fixture
def app(tmp_path):
    class Cfg(TestConfig):
        UPLOAD_FOLDER = str(tmp_path / "uploads")

    application = create_app(Cfg)
    assert application.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"), "tests must never touch MySQL"
    # Tests also query models between requests, so the fixture keeps an outer app
    # context. Flask-Login normally discards this cache with each request.
    @application.teardown_request
    def clear_request_user(_error):
        g.pop("_login_user", None)

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def second_client(app):
    """A second browser session (another user)."""
    return app.test_client()


@pytest.fixture
def logged_in(client):
    from tests.helpers import register
    register(client)
    return client
