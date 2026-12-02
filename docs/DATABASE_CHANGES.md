# Database changes

This upgrade adds SQLAlchemy models/tables:

- `saved_jobs`: user-owned provider listing bookmarks.
- `preparation_plans`: user-owned preparation plan metadata and method version.
- `preparation_tasks`: plan-owned schedule entries and completion state.
- `resume_drafts`: user-owned resume draft snapshots, grouped by a draft UUID and numbered version.

The `users` model adds relationships to these records. No existing ATS, interview or resume score columns are changed by these features. Readiness is computed from existing assessments and is not persisted as a new score.

For an existing database, run from `backend`:

```powershell
flask --app run upgrade-db
```

This runs `db.create_all()` to create missing tables and the existing additive column upgrader. It does not rebuild existing tables. Take a database backup before running this against important data. For a fresh database, use `flask --app run init-db`.
