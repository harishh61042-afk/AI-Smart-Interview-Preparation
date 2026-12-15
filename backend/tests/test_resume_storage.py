from types import SimpleNamespace

from app import utils
from vercel.blob import sync as blob


def test_private_blob_resume_round_trip(app, monkeypatch):
    app.config["RESUME_STORAGE"] = "vercel_blob"
    remote = {}
    seen = {}

    def put(pathname, body, **kwargs):
        seen["put"] = (pathname, kwargs)
        remote[pathname] = body
        return SimpleNamespace(pathname=pathname)

    def get(pathname, *, access):
        seen["get"] = (pathname, access)
        return SimpleNamespace(body=remote[pathname])

    def delete(pathname):
        seen["delete"] = pathname
        remote.pop(pathname, None)

    monkeypatch.setattr(blob, "put_blob", put)
    monkeypatch.setattr(blob, "get_blob", get)
    monkeypatch.setattr(blob, "delete_blob", delete)

    payload = b"private resume test payload"
    stored_name = "8bf227eaa8a5440194711a116d64aa92.pdf"
    local_path = utils.save_resume_file(stored_name, payload)

    assert seen["put"][0] == f"resumes/{stored_name}"
    assert seen["put"][1]["access"] == "private"
    assert open(local_path, "rb").read() == payload
    assert utils.read_resume_file(stored_name) == payload
    assert seen["get"] == (f"resumes/{stored_name}", "private")

    utils.remove_file(stored_name)
    assert seen["delete"] == f"resumes/{stored_name}"
    assert not remote
