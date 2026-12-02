import functools
import math

from flask import (
    Flask, abort, flash, g, redirect, render_template, request, send_from_directory,
    session, url_for,
)

import database
import files
import models
import users
from config import Config


def login_required(view):
    """Send anonymous visitors to the login page, then back where they were going."""
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)
    return wrapped


def _safe_next(target):
    """Only allow redirects to a path on this site, never to another host."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("index")


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    database.init_app(app)

    with app.app_context():
        database.ensure_db()

    @app.before_request
    def load_user():
        user_id = session.get("user_id")
        g.user = users.get_user(user_id) if user_id is not None else None
        if user_id is not None and g.user is None:
            session.clear()  # The account no longer exists.

    @app.context_processor
    def inject_globals():
        return {"SEMESTERS": models.SEMESTERS}

    # ---------- Accounts ----------

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("index"))
        form, errors = {}, {}
        if request.method == "POST":
            # Never send the password back to the page.
            form = {k: v for k, v in request.form.items() if "password" not in k}
            try:
                users.create_user(users.validate_registration(request.form))
                flash("Your account has been created. You can now log in.", "success")
                return redirect(url_for("login"))
            except models.ValidationError as exc:
                errors = exc.errors
                flash("Please fix the errors below.", "error")
        return render_template(
            "register.html", form=form, errors=errors, min_length=users.MIN_PASSWORD_LENGTH
        )

    @app.route("/login", methods=["GET", "POST"])
    def login():
        next_url = request.values.get("next", "")
        if g.user:
            return redirect(_safe_next(next_url))
        email = ""
        if request.method == "POST":
            email = request.form.get("email", "").strip()
            user = users.authenticate(email, request.form.get("password"))
            if user is None:
                flash("Invalid email or password.", "error")
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash(f"Welcome, {user['full_name']}!", "success")
                return redirect(_safe_next(next_url))
        return render_template("login.html", email=email, next_url=next_url)

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login"))

    # ---------- Dashboard and students ----------

    @app.route("/")
    @login_required
    def index():
        per_page = app.config["STUDENTS_PER_PAGE"]
        totals, by_career = models.get_stats()
        students, total = models.list_students(per_page=per_page)
        return render_template(
            "index.html",
            totals=totals,
            by_career=by_career,
            students=students,
            total=total,
        )

    @app.route("/students")
    @login_required
    def student_list():
        search = request.args.get("q", "").strip()
        career = request.args.get("career", "")
        semester = request.args.get("semester", type=int)
        page = max(request.args.get("page", 1, type=int), 1)
        per_page = app.config["STUDENTS_PER_PAGE"]

        students, total = models.list_students(search, career, semester, page, per_page)
        pages = max(math.ceil(total / per_page), 1)
        return render_template(
            "students/list.html",
            students=students,
            total=total,
            page=page,
            pages=pages,
            careers=models.list_careers(),
            filters={"q": search, "career": career, "semester": semester or ""},
        )

    @app.route("/students/new", methods=["GET", "POST"])
    @login_required
    def student_create():
        form, errors = request.form.to_dict(), {}
        if request.method == "POST":
            try:
                student_id = models.create_student(models.validate(form))
                flash("Student created successfully.", "success")
                return redirect(url_for("student_detail", student_id=student_id))
            except models.ValidationError as exc:
                errors = exc.errors
                flash("Please fix the errors below.", "error")
        return render_template(
            "students/form.html",
            form=form,
            errors=errors,
            title="New student",
            careers=models.list_careers(),
        )

    @app.route("/students/<int:student_id>")
    @login_required
    def student_detail(student_id):
        student = models.get_student(student_id) or abort(404)
        return render_template(
            "students/detail.html",
            student=student,
            files=files.list_files(student_id),
            accept=",".join(files.ALLOWED_EXTENSIONS),
            max_file_size=app.config["MAX_FILE_SIZE"],
        )

    @app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
    @login_required
    def student_edit(student_id):
        student = models.get_student(student_id) or abort(404)
        form, errors = dict(student), {}
        if request.method == "POST":
            form = request.form.to_dict()
            try:
                models.update_student(student_id, models.validate(form))
                flash("Student updated successfully.", "success")
                return redirect(url_for("student_detail", student_id=student_id))
            except models.ValidationError as exc:
                errors = exc.errors
                flash("Please fix the errors below.", "error")
        return render_template(
            "students/form.html",
            form=form,
            errors=errors,
            title=f"Edit {student['first_name']} {student['last_name']}",
            student=student,
            careers=models.list_careers(),
        )

    @app.route("/students/<int:student_id>/delete", methods=["POST"])
    @login_required
    def student_delete(student_id):
        student = models.get_student(student_id) or abort(404)
        stored_names = [f["stored_name"] for f in files.list_files(student_id)]
        models.delete_student(student_id)  # Also removes the student's file rows.
        files.delete_files_on_disk(stored_names)
        flash(f"Student {student['first_name']} {student['last_name']} deleted.", "success")
        return redirect(url_for("student_list"))

    # ---------- Student files ----------

    @app.route("/students/<int:student_id>/files", methods=["POST"])
    @login_required
    def file_upload(student_id):
        models.get_student(student_id) or abort(404)
        try:
            files.save_file(student_id, request.files.get("file"))
            flash("File uploaded.", "success")
        except models.ValidationError as exc:
            flash(exc.errors["file"], "error")
        return redirect(url_for("student_detail", student_id=student_id) + "#files")

    def _send_file(student_id, file_id, as_attachment):
        record = files.get_file(student_id, file_id) or abort(404)
        response = send_from_directory(
            app.config["UPLOAD_FOLDER"],
            record["stored_name"],
            mimetype=record["mime_type"],
            as_attachment=as_attachment,
            download_name=record["original_name"],
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.cache_control.private = True
        return response

    @app.route("/students/<int:student_id>/files/<int:file_id>")
    @login_required
    def file_view(student_id, file_id):
        return _send_file(student_id, file_id, as_attachment=False)

    @app.route("/students/<int:student_id>/files/<int:file_id>/download")
    @login_required
    def file_download(student_id, file_id):
        return _send_file(student_id, file_id, as_attachment=True)

    @app.route("/students/<int:student_id>/files/<int:file_id>/delete", methods=["POST"])
    @login_required
    def file_delete(student_id, file_id):
        record = files.get_file(student_id, file_id) or abort(404)
        files.delete_file(record)
        flash(f"File {record['original_name']} deleted.", "success")
        return redirect(url_for("student_detail", student_id=student_id) + "#files")

    @app.errorhandler(413)
    def file_too_large(_):
        flash(f"The file is larger than {app.config['MAX_FILE_SIZE'] // (1024 * 1024)} MB.", "error")
        student_id = (request.view_args or {}).get("student_id")
        if student_id is not None:
            return redirect(url_for("student_detail", student_id=student_id) + "#files")
        return redirect(url_for("index"))

    @app.errorhandler(404)
    def not_found(_):
        return render_template("404.html"), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
