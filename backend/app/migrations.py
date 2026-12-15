"""Safe, repeatable schema update for databases created BEFORE the multiple-choice / written-answer interview updates.

    flask --app run upgrade-db

It only ADDS missing columns (it never drops, renames or rewrites anything), so existing users, resumes, ATS reports,
skill gaps, career plans and old interview history are kept. Running it twice is harmless.
A brand-new database does not need it: `flask --app run init-db` already creates the latest schema.
"""
from hashlib import sha256
from sqlalchemy import inspect, text

# (table, column, SQL type and default) - plain SQL that both MySQL and SQLite understand
NEW_COLUMNS = [
    ("resumes", "extracted_text", "LONGTEXT NULL"),
    ("resumes", "extraction_method", "VARCHAR(30) NULL"),
    ("resumes", "extraction_quality", "FLOAT NULL"),
    ("resumes", "extraction_warnings", "JSON NULL"),
    ("interview_questions", "options", "JSON NULL"),
    ("interview_questions", "correct_index", "INTEGER NULL"),
    ("interview_questions", "explanation", "TEXT NULL"),
    ("interview_answers", "selected_index", "INTEGER NULL"),
    ("interview_answers", "is_correct", "BOOLEAN NULL"),
    ("interview_sessions", "quiz_format", "VARCHAR(10) NOT NULL DEFAULT 'text'"),   # existing rows = old typed interviews
    ("interview_sessions", "correct_count", "INTEGER NULL"),
    ("interview_sessions", "incorrect_count", "INTEGER NULL"),
    ("interview_sessions", "score_pct", "FLOAT NULL"),
    # written-answer update
    ("interview_questions", "kind", "VARCHAR(10) NOT NULL DEFAULT 'mcq'"),
    ("answer_evaluations", "communication", "FLOAT NULL"),
    ("interview_answers", "input_method", "VARCHAR(10) NULL"),
]


def missing_columns(engine):
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    result = []
    for table, column, ddl in NEW_COLUMNS:
        if table not in tables:
            continue   # table does not exist yet: create_all() will create it with every column
        if column not in {c["name"] for c in insp.get_columns(table)}:
            result.append((table, column, ddl))
    return result


def upgrade_schema(engine):
    """Add the missing columns. Returns the list of 'table.column' names that were added."""
    with engine.begin() as connection:
        return _apply_additions(connection)


def _apply_additions(connection):
    added = []
    for table, column, ddl in missing_columns(connection):
        connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
        added.append(f"{table}.{column}")
    return added


def initialize_schema(db):
    """Run additive changes under a database-scoped lock on MySQL and TiDB."""
    from .resume.storage import initialize_usage

    engine = db.engine
    with engine.connect() as connection:
        mysql = engine.dialect.name in {"mysql", "mariadb"}
        lock = "smartprep-" + sha256((engine.url.database or "").encode()).hexdigest()[:40]
        if mysql and connection.scalar(text("SELECT GET_LOCK(:name, 40)"), {"name": lock}) != 1:
            raise RuntimeError("Timed out waiting for the SmartPrep schema lock.")
        try:
            db.metadata.create_all(connection)
            added = _apply_additions(connection)
            initialize_usage(connection)
            connection.commit()
            return added
        finally:
            if mysql:
                try:
                    connection.scalar(text("SELECT RELEASE_LOCK(:name)"), {"name": lock})
                except Exception:
                    connection.invalidate()
                    raise
