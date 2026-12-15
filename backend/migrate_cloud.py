"""Create any missing tables and apply additive schema migrations on a configured DB.

Run once after setting the production database environment variables:
    python backend/migrate_cloud.py
"""
from run import app
from app.extensions import db
from app.migrations import initialize_schema


with app.app_context():
    added = initialize_schema(db)

print("Database schema is ready." if not added else "Added columns: " + ", ".join(added))
