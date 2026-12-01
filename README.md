# Hiring Portal

A Python full-stack recruitment platform connecting candidates and recruiters through a responsive purple-themed web interface.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) ![Flask](https://img.shields.io/badge/Flask-000000?logo=flask) ![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite) ![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)

## Features

- Candidate and recruiter registration, login and logout
- Role-based dashboards and access control
- Recruiter job creation, editing and deletion
- Search by job title, company or location
- Candidate applications with duplicate prevention
- Application status: Pending, Shortlisted, Selected or Rejected
- Password hashing, CSRF protection and parameterized SQL
- Responsive HTML/CSS interface with Jinja templates

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Templates | Jinja |
| Database | SQLite |
| Authentication | Flask sessions, Werkzeug password hashing |

## Screenshot

### Publish a job

![Recruiter job publishing form](screenshots/publish-job.png)

## Installation

Install Python 3.10 or newer and open the project folder in VS Code.

```bash
python -m venv .venv
```

On Windows (PowerShell):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

On macOS/Linux:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Visit http://127.0.0.1:5000. The SQLite database is created automatically. Register separate recruiter and candidate accounts with different email addresses.

## Architecture

```mermaid
flowchart LR
    A[Browser: HTML CSS JS] --> B[Flask routes]
    B --> C[SQLite database]
    C --> B
    B --> D[Jinja templates]
    D --> A
```

## Database architecture

```mermaid
erDiagram
    users ||--o{ jobs : owns
    users ||--o{ applications : submits
    jobs ||--o{ applications : receives
    users {
        int id PK
        string name
        string email UK
        string password
        string role
    }
    jobs {
        int id PK
        int owner FK
        string title
        string company
        string location
        string description
    }
    applications {
        int id PK
        int job FK
        int candidate FK
        string status
    }
```

The password field stores a hash. The combination of job and candidate is unique in applications. Deleting a job cascades to its applications.

## Project workflow

```mermaid
flowchart TD
    A[Register or log in] --> B{Role}
    B -->|Recruiter| C[Publish or manage jobs]
    B -->|Candidate| D[Search jobs]
    D --> E[Apply for a job]
    E --> F[Recruiter reviews application]
    C --> F
    F --> G[Update application status]
    G --> H[Candidate tracks status]
```

## Project structure

```text
Hiring_Portal/
  app.py
  requirements.txt
  README.md
  .gitignore
  templates/
  static/
  screenshots/
  docs/
```

## Demo

[Project overview video](docs/demo-overview.mp4) — a narrated-by-text walkthrough using an actual screenshot and explanatory slides, not a live recording.

To reproduce the workflow, register as a recruiter, publish a fictional job, log out, register as a candidate, apply, then return as recruiter to update the status. Log in as candidate to verify it.

## Limitations and future improvements

This is a local educational prototype. Resume uploads, email verification, password reset, rate limiting and production deployment are not implemented. Recruiter registration is open. Before deployment, configure a stable secret key, HTTPS, secure cookies and a production WSGI server. Never commit personal database records or secrets.
