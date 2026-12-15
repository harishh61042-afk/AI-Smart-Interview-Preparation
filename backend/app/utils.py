"""Helpers shared by the route modules: ownership checks, latest-record lookups, file handling."""
import os
import uuid
import mimetypes

from flask import abort, current_app
from flask_login import current_user
from werkzeug.utils import secure_filename

from .extensions import db
from .models import ATSEvaluation, InterviewSession, Resume, SkillGapAnalysis


def get_owned_or_404(model, obj_id):
    """Fetch a record by id; 404 if it does not exist OR belongs to another user (no information leak)."""
    obj = db.session.get(model, obj_id)
    if obj is None or getattr(obj, "user_id", None) != current_user.id:
        abort(404)
    return obj


def active_resumes():
    return (Resume.query.filter_by(user_id=current_user.id, deleted_at=None)
            .order_by(Resume.created_at.desc()).all())


def latest_resume():
    return (Resume.query.filter_by(user_id=current_user.id, deleted_at=None)
            .order_by(Resume.created_at.desc()).first())


def latest_evaluation():
    return ATSEvaluation.query.filter_by(user_id=current_user.id).order_by(ATSEvaluation.created_at.desc(), ATSEvaluation.id.desc()).first()


def latest_skill_gap():
    return SkillGapAnalysis.query.filter_by(user_id=current_user.id).order_by(SkillGapAnalysis.created_at.desc(), SkillGapAnalysis.id.desc()).first()


def completed_sessions():
    return InterviewSession.query.filter_by(user_id=current_user.id, status="completed").order_by(InterviewSession.completed_at.desc()).all()


def new_stored_filename(extension):
    """Server-generated, unguessable filename. The user's own filename is never used on disk."""
    return f"{uuid.uuid4().hex}.{extension}"


def upload_path(stored_filename):
    return os.path.join(current_app.config["UPLOAD_FOLDER"], secure_filename(stored_filename))


def _blob_path(stored_filename):
    # Only server-generated UUID filenames reach this helper.
    return f"resumes/{secure_filename(stored_filename)}"


def save_resume_file(stored_filename, data):
    """Persist a resume privately and keep a temporary/local copy for parsing."""
    path = upload_path(stored_filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if current_app.config.get("RESUME_STORAGE") == "vercel_blob":
        from vercel.blob import sync as blob
        content_type = mimetypes.guess_type(stored_filename)[0] or "application/octet-stream"
        blob.put_blob(_blob_path(stored_filename), data, access="private", content_type=content_type,
                      cache_control_max_age=0)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def read_resume_file(stored_filename):
    """Load the owner's private resume from Blob or the local development folder."""
    if current_app.config.get("RESUME_STORAGE") == "vercel_blob":
        from vercel.blob import sync as blob
        return blob.get_blob(_blob_path(stored_filename), access="private").body
    with open(upload_path(stored_filename), "rb") as fh:
        return fh.read()


def remove_file(stored_filename):
    if current_app.config.get("RESUME_STORAGE") == "vercel_blob":
        from vercel.blob import sync as blob
        blob.delete_blob(_blob_path(stored_filename))
    try:
        os.remove(upload_path(stored_filename))
    except OSError:
        pass


def is_safe_next(target):
    return bool(target) and target.startswith("/") and not target.startswith("//") and "\\" not in target
