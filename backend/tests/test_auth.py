import pytest

from app.models import User
from tests.helpers import PASSWORD, login, logout, register

PROTECTED = ["/dashboard", "/resume/upload", "/skills/", "/interview/", "/career/", "/history", "/profile", "/ats/compare"]


def test_registration_creates_user_with_hashed_password(client):
    resp = register(client)
    assert resp.status_code == 200
    user = User.query.filter_by(email="test@example.com").first()
    assert user is not None
    assert user.password_hash != PASSWORD and PASSWORD not in user.password_hash
    assert user.check_password(PASSWORD)
    assert not user.check_password("wrong-password1")


def test_duplicate_email_is_rejected(client, second_client):
    register(client)
    resp = register(second_client, name="Other Person")
    assert b"already exists" in resp.data
    assert User.query.filter_by(email="test@example.com").count() == 1


@pytest.mark.parametrize("password", ["short1", "onlyletters", "12345678"])
def test_weak_passwords_are_rejected(client, password):
    resp = register(client, password=password)
    assert User.query.count() == 0
    assert resp.status_code == 200


def test_required_fields_are_validated(client):
    resp = client.post("/register", data={"name": "", "email": "not-an-email", "password": "", "confirm": ""})
    assert resp.status_code == 200 and User.query.count() == 0


def test_login_and_logout(client):
    register(client)
    logout(client)
    assert client.get("/dashboard").status_code == 302
    resp = login(client)
    assert b"Welcome" in resp.data
    assert client.get("/dashboard").status_code == 200
    logout(client)
    assert client.get("/dashboard").status_code == 302


def test_login_with_wrong_password_fails(client):
    register(client)
    logout(client)
    resp = login(client, password="Wrong-pass1")
    assert b"Invalid email or password" in resp.data
    assert client.get("/dashboard").status_code == 302


@pytest.mark.parametrize("url", PROTECTED)
def test_protected_routes_redirect_to_login(client, url):
    resp = client.get(url)
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]


def test_login_ignores_unsafe_next_url(client):
    register(client)
    logout(client)
    resp = client.post("/login?next=//evil.example.com", data={"email": "test@example.com", "password": PASSWORD})
    assert resp.status_code == 302 and "evil.example.com" not in resp.headers["Location"]


def test_edit_profile(logged_in):
    resp = logged_in.post("/profile/edit", data={"name": "New Name", "target_role": "Data Analyst", "career_goals": "Learn SQL"},
                          follow_redirects=True)
    assert b"Profile updated" in resp.data
    user = User.query.filter_by(email="test@example.com").first()
    assert user.name == "New Name" and user.target_role == "Data Analyst"


def test_change_password_requires_current_password(client):
    register(client)
    bad = client.post("/profile/password", data={"current_password": "Wrong-pass1", "new_password": "NewPass123", "confirm": "NewPass123"},
                      follow_redirects=True)
    assert b"incorrect" in bad.data
    ok = client.post("/profile/password", data={"current_password": PASSWORD, "new_password": "NewPass123", "confirm": "NewPass123"},
                     follow_redirects=True)
    assert b"Password changed" in ok.data
    logout(client)
    assert b"Welcome back" in login(client, password="NewPass123").data


def test_delete_account_removes_user_data(client):
    register(client)
    resp = client.post("/profile/delete", data={"password": PASSWORD}, follow_redirects=True)
    assert b"deleted" in resp.data
    assert User.query.count() == 0
