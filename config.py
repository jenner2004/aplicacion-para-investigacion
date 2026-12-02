import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    DATABASE = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "instance", "students.db"))
    STUDENTS_PER_PAGE = 10
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Uploaded files live outside static/, so they are only served to logged-in users.
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", os.path.join(BASE_DIR, "instance", "uploads"))
    MAX_FILE_SIZE = 5 * 1024 * 1024
    # Requests a little over the file limit are refused before they are read.
    MAX_CONTENT_LENGTH = MAX_FILE_SIZE + 64 * 1024
