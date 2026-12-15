"""Transactional original-file storage for hosts with an ephemeral filesystem."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import current_app
from sqlalchemy import func, select, update

from ..extensions import db
from ..models import Resume, ResumeFile, ResumeStorageUsage, User

USAGE_ID = 1
MAX_FILE_BYTES = 5 * 1024 * 1024  # Leaves room below TiDB's 6 MiB row limit.


class StorageFull(Exception):
    """The file exceeds the limit or the app's storage budget is exhausted."""


def uses_database():
    return current_app.config.get("RESUME_STORAGE") == "database"


@contextmanager
def temporary_original(stored_filename, data):
    with TemporaryDirectory(prefix="resume-", dir=current_app.config["UPLOAD_FOLDER"]) as directory:
        path = Path(directory) / stored_filename
        path.write_bytes(data)
        yield str(path)


def lock_owner(user_id):
    return db.session.execute(select(User.id).where(User.id == user_id).with_for_update()).scalar_one()


def store(resume, data):
    """Store the file with a new resume. The caller commits the file and resume together."""
    size = len(data)
    limit = current_app.config["RESUME_STORAGE_BUDGET"]
    if not 0 < size <= MAX_FILE_BYTES or size > limit:
        raise StorageFull
    lock_owner(resume.user_id)
    reserved = db.session.execute(update(ResumeStorageUsage).where(
        ResumeStorageUsage.id == USAGE_ID,
        ResumeStorageUsage.used_bytes <= limit - size,
    ).values(used_bytes=ResumeStorageUsage.used_bytes + size))
    if reserved.rowcount != 1:
        raise StorageFull
    db.session.add(resume)
    db.session.flush()
    db.session.add(ResumeFile(resume_id=resume.id, size_bytes=size, data=data))


def read(resume_id):
    data = db.session.scalar(select(ResumeFile.data).where(ResumeFile.resume_id == resume_id))
    if data is None:
        raise FileNotFoundError
    return data


def remove(user_id, resume_id=None):
    """Delete originals and reclaim their quota in the caller's transaction."""
    lock_owner(user_id)
    query = select(ResumeFile).join(Resume).where(Resume.user_id == user_id)
    if resume_id is not None:
        query = query.where(ResumeFile.resume_id == resume_id)
    # Fetch sizes without loading the original files during deletion.
    rows = db.session.execute(query.with_only_columns(ResumeFile.resume_id, ResumeFile.size_bytes)
                              .with_for_update()).all()
    if not rows:
        return
    ids, sizes = zip(*rows)
    db.session.query(ResumeFile).filter(ResumeFile.resume_id.in_(ids)).delete(synchronize_session=False)
    updated = db.session.execute(update(ResumeStorageUsage).where(
        ResumeStorageUsage.id == USAGE_ID,
    ).values(used_bytes=ResumeStorageUsage.used_bytes - sum(sizes)))
    if updated.rowcount != 1:
        raise RuntimeError("Resume storage counter is missing. Run the schema upgrade.")


def initialize_usage(connection):
    """Initialize the counter once under the deployment migration lock."""
    if connection.scalar(select(ResumeStorageUsage.id).where(ResumeStorageUsage.id == USAGE_ID)) is None:
        used = connection.scalar(select(func.coalesce(func.sum(ResumeFile.size_bytes), 0)))
        connection.execute(ResumeStorageUsage.__table__.insert().values(id=USAGE_ID, used_bytes=used))
