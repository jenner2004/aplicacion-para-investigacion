import os
import shutil
import sqlite3
import unicodedata

import click
from flask import current_app, g


def fold(text):
    """Lowercase and strip accents, so "MARTÍNEZ" and "martinez" compare equal."""
    if text is None:
        return None
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).casefold()


def get_db():
    """Return a SQLite connection bound to the current request."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        # Lets queries call fold() for accent- and case-insensitive search.
        g.db.create_function("fold", 1, fold, deterministic=True)
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# Dropped in this order, so tables that point at others go first.
TABLES = ("student_files", "students", "users")


def create_tables():
    """Create any missing tables. Safe to run on an existing database."""
    os.makedirs(os.path.dirname(current_app.config["DATABASE"]), exist_ok=True)
    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))


def init_db():
    """Drop every table, delete uploaded files and recreate the schema from scratch."""
    db = get_db()
    for table in TABLES:
        db.execute(f"DROP TABLE IF EXISTS {table}")
    shutil.rmtree(current_app.config["UPLOAD_FOLDER"], ignore_errors=True)
    create_tables()


def ensure_db():
    """Create the database and any tables added since it was first created."""
    create_tables()
    close_db()


SAMPLE_STUDENTS = [
    ("Ana", "Martínez", "0912345678", "ana.martinez@uni.edu", "Computer Science", 5),
    ("Luis", "García", "1723456789", "luis.garcia@uni.edu", "Mechanical Engineering", 7),
    ("María", "López", "0934567890", "maria.lopez@uni.edu", "Medicine", 10),
    ("Carlos", "Pérez", "1345678901", "carlos.perez@uni.edu", "Law", 8),
    ("Sofía", "Ramírez", "0956789012", "sofia.ramirez@uni.edu", "Psychology", 3),
    ("Diego", "Torres", "1767890123", "diego.torres@uni.edu", "Computer Science", 1),
]


def seed_db():
    db = get_db()
    db.executemany(
        """INSERT INTO students (first_name, last_name, cedula, email, career, semester)
           VALUES (?, ?, ?, ?, ?, ?)""",
        SAMPLE_STUDENTS,
    )
    db.commit()


@click.command("init-db")
@click.option("--seed", is_flag=True, help="Insert sample students after creating the tables.")
def init_db_command(seed):
    """Drop and recreate the database tables and delete uploaded files."""
    init_db()
    click.echo("Database initialized.")
    if seed:
        seed_db()
        click.echo(f"Inserted {len(SAMPLE_STUDENTS)} sample students.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
