import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db
from models import EMAIL_RE, ValidationError

MIN_PASSWORD_LENGTH = 8
# Checked when the email is unknown, so a failed login takes the same time either way.
_DUMMY_HASH = generate_password_hash("not-a-real-password")


def validate_registration(form):
    """Clean and validate registration data. Returns a dict ready for the database."""
    full_name = " ".join((form.get("full_name") or "").split())
    email = (form.get("email") or "").strip().lower()
    password = form.get("password") or ""
    confirm = form.get("confirm_password") or ""
    errors = {}

    if not full_name:
        errors["full_name"] = "This field is required."
    elif len(full_name) > 100:
        errors["full_name"] = "Full name must be 100 characters or fewer."

    if not email:
        errors["email"] = "This field is required."
    elif not EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email address."

    if len(password) < MIN_PASSWORD_LENGTH:
        errors["password"] = f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    elif password != confirm:
        errors["confirm_password"] = "Passwords do not match."

    if errors:
        raise ValidationError(errors)
    return {"full_name": full_name, "email": email, "password": password}


def create_user(data):
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
            (data["full_name"], data["email"], generate_password_hash(data["password"])),
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError({"email": "An account with this email already exists."}) from exc
    return cur.lastrowid


def get_user(user_id):
    return get_db().execute(
        "SELECT id, full_name, email FROM users WHERE id = ?", (user_id,)
    ).fetchone()


def authenticate(email, password):
    """Return the user if the email and password match, otherwise None."""
    email = (email or "").strip().lower()
    user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        check_password_hash(_DUMMY_HASH, password or "")
        return None
    if not check_password_hash(user["password_hash"], password or ""):
        return None
    return user
