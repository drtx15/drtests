# Desktop Testing Application

This project is a desktop testing system built with Python and Tkinter.

## Features

- Admin login with username/password
- Admin panel with:
  - Results table (test history)
  - Add topics
  - Add levels
  - Add questions by section: true/false, multiple choice, one-answer, and open question
  - Assign a score/point value to each question
  - Configure random questions per attempt and shuffled answer variants
- Candidate registration:
  - Enter name
  - Select topic
  - Select level
- Anti-cheat:
  - Focus loss (for example alt-tab) counts as a violation
  - Up to 5 violations are allowed
  - More than 5 violations auto-fails and ends the test
- Session randomization:
  - Question order is shuffled every session
  - Admins can choose how many random questions appear per attempt
  - Answer options/variants can be shuffled per attempt
- Web test security:
  - Tests launch only from the dashboard Start button
  - Focus loss, hidden tabs, browser navigation, copy/paste, and blocked shortcut attempts are reported
  - Admin-configured secure-mode violation limits disqualify the attempt

## Run the desktop SQLite app

1. Install Python 3.10+.
2. Run:

```powershell
python app.py
```

## Default Admin Login

- Username: `admin`
- Password: `admin123`

The database file `testing_app.db` is created automatically on first run.

## Local Platform Setup With PostgreSQL

Use this path for the shared FastAPI backend, website UI, and desktop client.

### Prerequisites

- Python 3.10+
- Docker Desktop with Docker Compose

### One-time setup

```powershell
.\scripts\setup-local.ps1
```

If PowerShell blocks local scripts on your machine, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup-local.ps1
```

This creates `.venv`, copies `.env.example` to `.env` if needed, installs Python dependencies, and starts:

- PostgreSQL on `localhost:5432`
- Adminer on `http://127.0.0.1:8081`

The default local database URL is:

```text
postgresql+psycopg://tester:tester_password@localhost:5432/tester?sslmode=disable
```

### Run the API

```powershell
.\scripts\run-api.ps1
```

If scripts are blocked:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-api.ps1
```

Open:

- API docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### Run the web UI

In a second terminal:

```powershell
.\scripts\run-web.ps1
```

If scripts are blocked:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-web.ps1
```

Open: `http://127.0.0.1:8080`

### First-time platform account

Create the first super admin once with `POST /auth/bootstrap-super-admin` in the API docs. After that, use `POST /auth/login`, then create admins/users and test content from the admin endpoints or web UI.

## New: Internet-Hosted Platform Backend

To support shared credentials between website + desktop app, web-based admin panel, credits, configurable timers, and profile statistics, this repository now includes `platform_api.py` (FastAPI backend).

### What it adds

- Separate API + database layer that can be hosted independently from clients
- Role-based users:
  - `super_admin` can create `admin` and `user`
  - `admin` can create `user` and add credits
- Shared login credentials for all clients (website + desktop)
- Credits model (`1 credit = 1 test try`)
- Admin-managed test settings:
  - `duration_seconds` (custom timer)
  - `passing_percent` (required success rate)
  - `questions_per_attempt` (`0` means use every question, otherwise randomly select that many)
  - `shuffle_options` (randomly places answer variants for each attempt)
  - `max_cheat_violations` (secure-mode violations allowed before disqualification)
- Admin-managed questions with per-question score values and four supported sections:
  - `true_false`
  - `multiple_choice`
  - `one_answer`
  - `open_question`
- Successful test pass email notification (SMTP-based)
- User profile endpoint with:
  - total tests done
  - passed/failed count
  - success rate percent

### Run the backend manually

1. Install dependencies:

```powershell
pip install -r platform_requirements.txt
```

2. (Optional but recommended) configure environment variables or copy `.env.example` to `.env`:

- `DATABASE_URL` (example: PostgreSQL URL in production)
- `JWT_SECRET`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_SENDER`

For local Docker PostgreSQL, use:

- `postgresql+psycopg://tester:tester_password@localhost:5432/tester?sslmode=disable`

For PostgreSQL on Render/Supabase, use a URL like:

- `postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require`

3. Start API server:

```powershell
uvicorn platform_api:app --host 0.0.0.0 --port 8000 --reload
```

4. Open API docs:

- `http://localhost:8000/docs`

### First-time setup flow

1. Call `POST /auth/bootstrap-super-admin` once to create first super admin.
2. Login using `POST /auth/login`.
3. Super admin creates admins via `POST /admin/users`.
4. Admin creates users and adds credits via:
   - `POST /admin/users`
   - `PATCH /admin/users/{user_id}/credits`
5. Admin configures tests:
   - `POST /admin/test-configs`
   - `POST /admin/questions` with `question_type`, `points`, options/correct indices, or accepted open answers

## New UI Applications

This repository now treats the website as the primary client UI connected to the shared backend API:

- `web_platform.py` -> website UI (user dashboard + admin tools)
- `desktop_client.py` -> legacy Tkinter client kept in the repo, no longer the main workflow

### Run website UI

```powershell
uvicorn web_platform:app --host 0.0.0.0 --port 8080 --reload
```

Open: `http://localhost:8080`

### Legacy desktop UI

```powershell
python desktop_client.py
```
