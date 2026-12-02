"""Entry point: python run.py  ->  http://127.0.0.1:5000"""
import click

from app import create_app
from app.extensions import db

app = create_app()


@app.cli.command("init-db")
def init_db():
    """Create all database tables (new databases)."""
    with app.app_context():
        db.create_all()
    click.echo("Database tables created.")


@app.cli.command("upgrade-db")
def upgrade_db():
    """Add the new multiple-choice interview columns to an EXISTING database. Keeps all data; safe to run twice."""
    from app.migrations import upgrade_schema
    with app.app_context():
        db.create_all()                      # creates any table that does not exist yet (never touches existing ones)
        added = upgrade_schema(db.engine)
    if added:
        click.echo("Added columns: " + ", ".join(added))
    else:
        click.echo("Database is already up to date.")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
