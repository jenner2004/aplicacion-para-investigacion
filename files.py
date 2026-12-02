import os
import uuid

from flask import current_app

from database import get_db
from models import ValidationError

# Allowed types: name extensions people may upload, and the extension we store them under.
FILE_TYPES = {
    "image/jpeg": {"extensions": {".jpg", ".jpeg"}, "stored": ".jpg"},
    "image/png": {"extensions": {".png"}, "stored": ".png"},
    "image/gif": {"extensions": {".gif"}, "stored": ".gif"},
    "image/webp": {"extensions": {".webp"}, "stored": ".webp"},
    "application/pdf": {"extensions": {".pdf"}, "stored": ".pdf"},
}
ALLOWED_EXTENSIONS = sorted({ext for t in FILE_TYPES.values() for ext in t["extensions"]})


def _detect_type(head):
    """Work out the real file type from its first bytes, ignoring the file name."""
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    return None


def _clean_name(filename):
    """Keep only the file's own name (no folders) and cap its length."""
    name = os.path.basename((filename or "").replace("\\", "/")).strip()
    name = "".join(ch for ch in name if ch.isprintable())
    if len(name) > 150:
        root, ext = os.path.splitext(name)
        name = root[: 150 - len(ext)] + ext
    return name or "file"


def path_for(stored_name):
    return os.path.join(current_app.config["UPLOAD_FOLDER"], stored_name)


def save_file(student_id, upload):
    """Check an uploaded file and store it for a student. Returns the new file id."""
    if upload is None or not upload.filename:
        raise ValidationError({"file": "Choose a file to upload."})

    original_name = _clean_name(upload.filename)
    ext = os.path.splitext(original_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError({"file": "Only photos (JPG, PNG, GIF, WEBP) and PDF files are allowed."})

    stream = upload.stream
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(0)
    max_size = current_app.config["MAX_FILE_SIZE"]
    if size == 0:
        raise ValidationError({"file": "The file is empty."})
    if size > max_size:
        raise ValidationError({"file": f"The file is larger than {max_size // (1024 * 1024)} MB."})

    mime_type = _detect_type(stream.read(16))
    stream.seek(0)
    if mime_type is None or ext not in FILE_TYPES[mime_type]["extensions"]:
        raise ValidationError({"file": "The file's contents do not match a photo or PDF."})

    # A random name on disk, so names from users never touch the file system.
    stored_name = uuid.uuid4().hex + FILE_TYPES[mime_type]["stored"]
    upload.save(path_for(stored_name))

    db = get_db()
    try:
        cur = db.execute(
            """INSERT INTO student_files (student_id, original_name, stored_name, mime_type, size)
               VALUES (?, ?, ?, ?, ?)""",
            (student_id, original_name, stored_name, mime_type, size),
        )
        db.commit()
    except Exception:
        os.remove(path_for(stored_name))
        raise
    return cur.lastrowid


def list_files(student_id):
    return get_db().execute(
        "SELECT * FROM student_files WHERE student_id = ? ORDER BY uploaded_at DESC, id DESC",
        (student_id,),
    ).fetchall()


def get_file(student_id, file_id):
    return get_db().execute(
        "SELECT * FROM student_files WHERE id = ? AND student_id = ?", (file_id, student_id)
    ).fetchone()


def _remove_from_disk(stored_name):
    try:
        os.remove(path_for(stored_name))
    except FileNotFoundError:
        pass


def delete_file(file_row):
    db = get_db()
    db.execute("DELETE FROM student_files WHERE id = ?", (file_row["id"],))
    db.commit()
    _remove_from_disk(file_row["stored_name"])


def delete_files_on_disk(stored_names):
    """Remove files whose database rows are already gone (e.g. the student was deleted)."""
    for name in stored_names:
        _remove_from_disk(name)
