import re
import sqlite3

from database import fold, get_db

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CEDULA_RE = re.compile(r"^\d{6,13}$")
SEMESTERS = list(range(1, 13))
FIELDS = ["first_name", "last_name", "cedula", "email", "career", "semester"]


class ValidationError(Exception):
    def __init__(self, errors):
        super().__init__("Invalid student data")
        self.errors = errors


def validate(form):
    """Clean and validate form data. Returns a dict ready for the database."""
    data = {f: " ".join((form.get(f) or "").split()) for f in FIELDS}
    errors = {}

    for field in FIELDS:
        if not data[field]:
            errors[field] = "This field is required."

    for field in ("first_name", "last_name", "career"):
        if len(data[field]) > 100:
            errors[field] = "Must be 100 characters or fewer."

    # Accept "091-234 5678" or "0912345678"; store digits only.
    data["cedula"] = re.sub(r"[\s.\-]", "", data["cedula"])
    if data["cedula"] and not CEDULA_RE.match(data["cedula"]):
        errors["cedula"] = "The ID number must contain only digits (6 to 13)."

    data["email"] = data["email"].lower()
    if data["email"] and not EMAIL_RE.match(data["email"]):
        errors["email"] = "Enter a valid email address."

    if data["semester"]:
        try:
            data["semester"] = int(data["semester"])
            if data["semester"] not in SEMESTERS:
                raise ValueError
        except ValueError:
            errors["semester"] = "Semester must be a whole number between 1 and 12."

    if errors:
        raise ValidationError(errors)
    return data


def _integrity_errors(exc):
    msg = str(exc)
    if "cedula" in msg:
        return {"cedula": "A student with this ID number already exists."}
    if "email" in msg:
        return {"email": "A student with this email already exists."}
    return {"__all__": "The student could not be saved."}


def _like(term):
    """Build a LIKE pattern that treats % and _ typed by the user as plain text."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _search_clauses(search):
    """Every word must match the first name, last name, email or cédula.

    Matching ignores accents and case, and words can come in any order,
    so "martinez ana" finds "Ana Martínez".
    """
    where, params = [], []
    # "091-234 5678" is one cédula, not three words.
    digits = re.sub(r"[\s.\-]", "", search or "")
    terms = [digits] if digits.isdigit() else fold(search).split()
    for term in terms:
        cedula_term = re.sub(r"[.\-]", "", term) or term
        where.append(
            "(fold(first_name) LIKE ? ESCAPE '\\' OR fold(last_name) LIKE ? ESCAPE '\\'"
            " OR fold(email) LIKE ? ESCAPE '\\' OR cedula LIKE ? ESCAPE '\\')"
        )
        params += [_like(term)] * 3 + [_like(cedula_term)]
    return where, params


def list_students(search="", career="", semester=None, page=1, per_page=10):
    where, params = _search_clauses(search)
    if career:
        where.append("career = ?")
        params.append(career)
    if semester:
        where.append("semester = ?")
        params.append(semester)
    clause = f"WHERE {' AND '.join(where)}" if where else ""

    db = get_db()
    total = db.execute(f"SELECT COUNT(*) FROM students {clause}", params).fetchone()[0]
    rows = db.execute(
        f"SELECT * FROM students {clause} ORDER BY last_name, first_name LIMIT ? OFFSET ?",
        params + [per_page, (page - 1) * per_page],
    ).fetchall()
    return rows, total


def get_student(student_id):
    return get_db().execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()


def create_student(data):
    db = get_db()
    try:
        cur = db.execute(
            f"INSERT INTO students ({', '.join(FIELDS)}) VALUES ({', '.join('?' * len(FIELDS))})",
            [data[f] for f in FIELDS],
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError(_integrity_errors(exc)) from exc
    return cur.lastrowid


def update_student(student_id, data):
    db = get_db()
    assignments = ", ".join(f"{f} = ?" for f in FIELDS)
    try:
        db.execute(
            f"UPDATE students SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            [data[f] for f in FIELDS] + [student_id],
        )
        db.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError(_integrity_errors(exc)) from exc


def delete_student(student_id):
    db = get_db()
    db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()


def list_careers():
    rows = get_db().execute("SELECT DISTINCT career FROM students ORDER BY career").fetchall()
    return [r["career"] for r in rows]


def get_stats():
    db = get_db()
    totals = db.execute(
        """SELECT COUNT(*) AS total,
                  COUNT(DISTINCT career) AS careers,
                  ROUND(AVG(semester), 1) AS avg_semester
           FROM students"""
    ).fetchone()
    by_career = db.execute(
        """SELECT career, COUNT(*) AS count, ROUND(AVG(semester), 1) AS avg_semester
           FROM students GROUP BY career ORDER BY count DESC, career"""
    ).fetchall()
    return totals, by_career
