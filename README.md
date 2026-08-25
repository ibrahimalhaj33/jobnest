# JobNest JO

A platform connecting students and graduates in Jordan with employers and
training providers.

Advanced Software Engineering project, supervised by Prof. Amjad Hudaib,
Summer 2025/2026.

| Student ID | Name | Section |
| --- | --- | --- |
| 0225496 | Layan Mosa Saleh | 1 |
| 0207686 | Rola Mustafa Mohammad Qoqazeh | 1 |
| 0222031 | Maryam Abaza | 1 |
| 0226073 | Ibrahim Ahmad Alhaj Abed | 1 |

---

## Architecture

```
React + TypeScript (Vite)      the interface, http://localhost:5173
            |
            |  REST over HTTP, token authentication
            v
Django REST Framework          the API, http://localhost:8000/api
            |
            v
Django ORM                     models, migrations, validation
            |
            v
SQLite                         swappable for PostgreSQL via DATABASE_URL
```

| Layer | Directory | Details |
| --- | --- | --- |
| Frontend | `jobnset-frontend/` | [README](jobnset-frontend/README.md) |
| Backend | `backend/` | [README](backend/README.md) |

---

## Running the project

Two terminals.

**Backend**

```bash
cd backend
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Put a generated secret key in `.env` first:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

**Frontend**

```bash
cd jobnset-frontend
npm install
copy .env.example .env
npm run dev
```

Then open `http://localhost:5173`.

### Demo accounts

Password `jobnest123` for all of them.

| Role | Email |
| --- | --- |
| Administrator | `admin@jobnest.jo` |
| Employer | `hiring@codelabs.jo` |
| Job seeker | `maryam@example.com` |

Each role sees a different interface, so use a private window to sign in as a
second role side by side.

---

## Requirements coverage

All 34 functional requirements from the report are implemented; five are
narrower than written because they need paid or gated third-party services.
See **[REQUIREMENTS.md](REQUIREMENTS.md)** for the requirement-by-requirement
status and the exact wording to use in the report.

---

## Database

Eighteen models across six Django apps.

```
User (email login, role: SEEKER | EMPLOYER | ADMIN)
 |-- 1:1 -- SeekerProfile        alert preferences, GitHub and LinkedIn links
 |-- 1:1 -- EmployerProfile      company details, shown on the company page
 |-- 1:1 -- Resume               drives the match score and the PDF export
 |-- 1:N -- Job                  as employer
 |-- 1:N -- Application          as applicant
 |-- 1:N -- SavedJob
 |-- 1:N -- CourseRegistration
 |-- 1:N -- AssessmentAttempt
 |-- 1:N -- SupportTicket
 |-- 1:N -- Message              as sender
 `-- 1:N -- Notification         as recipient

Job          -- 1:N -- Application, SavedJob
Job          -- N:1 -- reviewed_by -> User (administrator)
Application  -- 1:1 -- InterviewFeedback
Application  -- 1:N -- Interview
Course       -- 1:N -- CourseRegistration
Assessment   -- 1:N -- Question -- 1:N -- Choice
Assessment   -- 1:N -- AssessmentAttempt
Conversation -- 1:N -- Message   (one thread per seeker/employer pair)
```

| App | Models | Why it exists |
| --- | --- | --- |
| `accounts` | User, SeekerProfile, EmployerProfile, Resume | Identity and the data attached to it |
| `jobs` | Job, SavedJob | Posting lifecycle and moderation |
| `applications` | Application, InterviewFeedback | The seeker/employer transaction and its permission rules |
| `training` | Course, CourseRegistration, Assessment, Question, Choice, AssessmentAttempt | Skills: what to learn and how to measure it |
| `messaging` | Conversation, Message, Interview, SupportTicket | Everything people write to each other or to the platform |
| `notifications` | Notification | Cross-cutting alerts written by the other apps |

A job posting is created as `PENDING` and only becomes visible to seekers once
an administrator approves it.

---

## Tests

```bash
cd backend
python manage.py test accounts jobs applications training notifications messaging
```

69 tests covering registration and login, role permissions, the job moderation
workflow, match scoring, applications, the accept/reject decision, the resume
PDF export and skill assessment grading.

---

## Scheduled tasks

The weekly summary email is sent by a management command, which a scheduled
task can run once a week:

```bash
python manage.py send_weekly_summary
```

New-job alerts need no schedule: they are sent the moment an administrator
approves a posting.

---

## Report documents

- [Part 1 — Chapters 1–4](JOBNEST%20JO%20-%20Part%201%20(Chapters%201-4).md)
- [Part 2 — Chapters 5–8](JOBNEST%20JO%20-%20Part%202%20(Chapters%205-8).md)
- [Requirements status](REQUIREMENTS.md)

### Corrections needed before submission

- **Sections 2.1, 2.2 and 5.1** describe a PHP, MySQL and Bootstrap
  implementation. The project is built with React, Django and SQLite.
- **NFQ3** states passwords are stored with bcrypt. Django hashes them with
  PBKDF2 by default; they are salted and hashed, but the algorithm named in the
  report is wrong.
- **Table 27 (test cases)** marks every case as passing. TC-16 (load testing)
  and TC-17 (HTTPS) are still not implemented and should not be claimed.
