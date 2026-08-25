# JobNest — Backend

REST API for the JobNest platform, built with Django and Django REST Framework.

- **Python** 3.14 · **Django** 6.1 · **DRF** 3.18 · **SQLite** (PostgreSQL-ready)

---

## Setup

From the `backend/` directory:

```bash
py -3 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Generate a secret key and paste it into `.env`:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

Create the database and load the demo data:

```bash
python manage.py migrate
python manage.py seed
```

Run the server:

```bash
python manage.py runserver
```

The API is then at `http://127.0.0.1:8000/api/` and the Django admin at
`http://127.0.0.1:8000/admin/`.

> **Run every command from inside `backend/`.** `manage.py test` discovers tests
> relative to the current directory, and running from elsewhere finds none.

### Demo accounts

Every seeded account uses the password `jobnest123`.

| Role | Email |
| --- | --- |
| Administrator | `admin@jobnest.jo` |
| Employer | `hiring@codelabs.jo` |
| Job seeker | `maryam@example.com` |

---

## Tests

```bash
python manage.py test accounts jobs applications training notifications
```

69 tests cover registration and login, role permissions, the job moderation
workflow, the match score, applications and the decision flow, the resume PDF
export (TC-13) and skill assessment grading (TC-14).

---

## Project layout

```
backend/
├── config/          settings, root URLs, WSGI/ASGI
├── accounts/        User, SeekerProfile, EmployerProfile, Resume, authentication
├── jobs/            Job, SavedJob, moderation, match scoring
├── applications/    Application and the accept/reject decision
├── training/        Course, CourseRegistration
└── notifications/   Notification
```

Each app owns one bounded concern. `accounts` holds identity and the profile
data attached to it (the resume is one-to-one with a seeker, so it lives here
rather than in an app of its own). `applications` is separate from `jobs`
because it carries the most involved permission rules — an application is
readable by its applicant and by the employer who owns the posting, and by
nobody else.

---

## Authentication

Token authentication. Register or log in, then send the returned key on every
subsequent request:

```
Authorization: Token <key>
```

Logging out deletes the token server-side.

---

## Roles

| Role | Can do |
| --- | --- |
| `SEEKER` | Browse approved jobs, apply, save jobs, track applications, build a resume, register for courses, manage alert preferences |
| `EMPLOYER` | Post jobs, edit and delete their own postings, review applicants for their own postings, accept or reject with a message |
| `ADMIN` | Everything above, plus the moderation queue: approve or reject job postings before they become visible |

A new posting is always created as `PENDING` and only reaches seekers once an
administrator approves it.

---

## Endpoints

### Authentication

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| POST | `/api/auth/register/` | — | Create an account, returns a token |
| POST | `/api/auth/login/` | — | Sign in, returns a token |
| POST | `/api/auth/logout/` | any | Invalidate the current token |
| GET | `/api/auth/me/` | any | The signed-in account and its profile |
| PATCH | `/api/auth/me/` | any | Update the account |
| DELETE | `/api/auth/me/` | any | Deactivate the account |
| POST | `/api/auth/password-reset/` | — | Email a reset link |
| POST | `/api/auth/password-reset/confirm/` | — | Set a new password |

### Profile and resume

| Method | Endpoint | Role | Purpose |
| --- | --- | --- | --- |
| GET, PATCH | `/api/profile/seeker/` | seeker | |
| GET, PATCH | `/api/profile/employer/` | employer | |
| GET, PUT | `/api/resume/` | seeker | Read and save the resume |
| GET | `/api/resume/pdf/` | seeker | Download the resume as a PDF file |

### Jobs

| Method | Endpoint | Role | Purpose |
| --- | --- | --- | --- |
| GET | `/api/jobs/` | any | Approved postings. Supports `?search=`, `?ordering=`, `?page=` |
| GET | `/api/jobs/{id}/` | any | One posting |
| GET | `/api/jobs/recommended/` | seeker | Approved postings ranked by resume match |
| POST | `/api/jobs/` | employer | Create a posting (starts `PENDING`) |
| PATCH, DELETE | `/api/jobs/{id}/` | owner | Edit or remove own posting |
| GET | `/api/jobs/mine/` | employer | Own postings, any status, with applicant counts |
| GET | `/api/jobs/pending/` | admin | Moderation queue |
| POST | `/api/jobs/{id}/approve/` | admin | Publish a posting |
| POST | `/api/jobs/{id}/reject/` | admin | Reject with an optional `review_note` |
| GET | `/api/jobs/{id}/applications/` | owner | Applicants for one own posting |
| GET, POST | `/api/saved-jobs/` | seeker | List or bookmark |
| DELETE | `/api/saved-jobs/{id}/` | owner | Remove a bookmark |

### Applications

| Method | Endpoint | Role | Purpose |
| --- | --- | --- | --- |
| POST | `/api/jobs/{id}/apply/` | seeker | Apply, optionally with a `cv_file` |
| GET | `/api/applications/` | seeker | Own applications |
| POST | `/api/applications/{id}/decide/` | job owner | Accept or reject, notifies the applicant |

### Training and assessments

| Method | Endpoint | Role | Purpose |
| --- | --- | --- | --- |
| GET | `/api/courses/` | any | |
| POST | `/api/courses/{id}/register/` | seeker | |
| GET | `/api/my-registrations/` | seeker | |
| GET | `/api/assessments/` | any | Available skill tests, with your best score |
| GET | `/api/assessments/{id}/` | any | Questions and choices, **without the answer key** |
| POST | `/api/assessments/{id}/submit/` | seeker | Grade answers, return the score and suggestions |
| GET | `/api/my-attempts/` | seeker | Assessment history |

### Notifications

| Method | Endpoint | Role |
| --- | --- | --- |
| GET | `/api/notifications/` | any |
| GET | `/api/notifications/unread-count/` | any |
| POST | `/api/notifications/{id}/read/` | owner |
| POST | `/api/notifications/read-all/` | any |

---

## Notes on design decisions

**Salary.** The interface shows one string such as `600-700 JOD/month`. The
database stores `salary_min`, `salary_max`, `currency` and `salary_period`
separately so postings can be searched and sorted, and the serializer rebuilds
the original string as a read-only `salary` field. The interface is unchanged.

**Match score.** The prototype displayed fixed percentages. The API computes the
score instead: it counts how many of the skills on the seeker's resume appear in
a posting's title or description, as a percentage clamped to 40–99. When a
seeker has listed no skills the score is `null` so the badge can be hidden
rather than showing a meaningless number. The implementation is in
`jobs/services.py`.

**Resume PDF.** `/api/resume/pdf/` builds the file with ReportLab and returns it
as `application/pdf`. Because the token travels in a header, the interface
fetches the file and saves it through a blob rather than a plain link, and
`CORS_EXPOSE_HEADERS` lets the browser read the filename from
`Content-Disposition`.

**Skill assessment.** Questions are served **without** their correct choice, so
answers can only be checked on the server. `submit` grades the attempt, records
the score, and returns which questions were wrong, an explanation for each, and
the courses covering the same skill area. A choice belonging to a different
question is ignored rather than counted, so a handcrafted request cannot raise a
score; unanswered questions count as wrong. Assessments are maintained in the
Django admin, where choices are edited inline with the correct one ticked. The
implementation is in `training/services.py`.

---

## Moving to PostgreSQL

Set one line in `.env` and re-run the migrations:

```
DATABASE_URL=postgres://user:password@localhost:5432/jobnest
```

No code changes are required — every query goes through the Django ORM.
