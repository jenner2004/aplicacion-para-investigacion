# Student Manager

A Flask + SQLite web app to manage university students.

- Accounts: register, log in, log out. Every student page requires login.
- Students: create, view, edit and delete (first name, last name, cédula, email, career, semester).
- Search by name, cédula or email (ignores accents and capitals), and filter by career and semester.
- Files: upload photos (JPG, PNG, GIF, WEBP) or PDFs for each student, then view or download them.
- Dashboard with totals and students per career. Bootstrap 5 design with light and dark mode.

## Requirements

- Python 3.9 or newer (`python3 --version`, or `python --version` on Windows)
- Internet access in the browser (Bootstrap and its icons load from a CDN)

## Get the code

```bash
git clone https://github.com/jenner2004/aplicacion-para-investigacion.git
cd aplicacion-para-investigacion
```

Or use **Code → Download ZIP** on GitHub and unzip it (the folder is named `aplicacion-para-investigacion-main`).

Instrucciones en español: [INSTRUCCIONES.md](INSTRUCCIONES.md).

## Install

Run these from the project folder (the one that contains `app.py`).

**1. Create a virtual environment** (keeps this project's packages separate):

```bash
python3 -m venv venv
```

On Windows use `python -m venv venv`.

**2. Activate it** (do this every time you open a new terminal):

```bash
source venv/bin/activate
```

On Windows (PowerShell): `venv\Scripts\Activate.ps1` — or in Command Prompt: `venv\Scripts\activate.bat`.
Your prompt now starts with `(venv)`.

**3. Install the dependencies:**

```bash
pip install -r requirements.txt
```

**4. Create the database** (optional — it is also created on first run). `--seed` adds 6 sample students:

```bash
flask --app app init-db --seed
```

> `init-db` deletes everything: students, user accounts and uploaded files. Only run it on a fresh install or when you want to start over.

## Run

```bash
flask --app app run --debug
```

Open http://127.0.0.1:5000, click **Register** to create your account, then log in.

Stop the server with `Ctrl+C`. If port 5000 is busy, add `--port 5050`.

## Where data is stored

| What | Where |
|---|---|
| Database | `instance/students.db` |
| Uploaded files | `instance/uploads/` |

Back up the whole `instance/` folder to keep everything.

## Configuration

Set these environment variables before starting the app:

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | `dev-secret-key-change-me` | Signs login sessions. **Change it outside development.** |
| `DATABASE_PATH` | `instance/students.db` | Database file |
| `UPLOAD_FOLDER` | `instance/uploads` | Where uploaded files are kept |

The file size limit (5 MB) is `MAX_FILE_SIZE` in `config.py`.

## Running for real users

`flask run` is for development only. For other people to use the app:

1. Generate a secret key and set it:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   export SECRET_KEY="paste-the-key-here"
   ```

   On Windows (PowerShell): `$env:SECRET_KEY="paste-the-key-here"`

2. Run it with a production server, for example Waitress (works on Linux, macOS and Windows):

   ```bash
   pip install waitress
   waitress-serve --listen=0.0.0.0:8000 app:app
   ```

3. Put it behind HTTPS (for example nginx or Caddy) before using it over the internet.

## Troubleshooting

| Problem | Fix |
|---|---|
| `flask: command not found` | The virtual environment isn't active — repeat step 2. |
| PowerShell says running scripts is disabled | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt. |
| `Address already in use` | Another program uses port 5000 — add `--port 5050`. |
| Pages look unstyled | The browser can't reach cdn.jsdelivr.net (no internet or blocked). |
| You moved or copied the project folder and `venv` stopped working | Delete the `venv` folder and repeat steps 1–3. |
