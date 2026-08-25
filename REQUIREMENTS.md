# Functional Requirements — Implementation Status

Every requirement from Table 7 of the report, and where it lives in the code.

**Fully implemented: 29 · Scoped: 5 · Not implemented: 0**

Five requirements could not be built exactly as written because they depend on
paid or gated third-party services. Each is marked **Scoped** with a note on
what was built instead. Everything else is complete.

---

## Implemented

| FR | Requirement | Where |
| --- | --- | --- |
| FR1 | User Registration | `POST /api/auth/register/` · sign-up screen with role and company |
| FR2 | Secure Login | Token auth, PBKDF2 hashing · `POST /api/auth/login/` |
| FR3 | Profile Management | `views/profile.tsx` · `/api/profile/seeker/`, `/api/profile/employer/` |
| FR4 | Job Posting | `POST /api/jobs/` · employer "Post a Job" |
| FR5 | Browse Job Listings | `GET /api/jobs/` · recommendations screen |
| FR6 | Search Engine | `?search=` on `/api/jobs/` · search bar |
| FR7 | Apply for Jobs | `POST /api/jobs/{id}/apply/` |
| FR8 | Resume Builder | `/api/resume/` · resume builder screen |
| FR9 | Skill Assessment | `training` app · quiz with server-side grading and advice |
| FR10 | Training Program Access | `/api/courses/` · courses screen |
| FR11 | Recommended Opportunities | `jobs/services.py` match score · `/api/jobs/recommended/` |
| FR12 | Favorite Listings | `/api/saved-jobs/` · Saved Jobs screen |
| FR13 | Employer Dashboard | `/api/jobs/stats/` · `views/dashboard.tsx` |
| FR14 | Admin Panel | Django admin · all models registered |
| FR15 | Post Approval / Moderation | `/api/jobs/pending/`, `approve`, `reject` · Supervisor Review |
| FR16 | Notifications | `notifications` app · bell with unread badge |
| FR17 | Messaging | `messaging` app · Conversation and Message, Messages screen |
| FR18 | Delete Account | `DELETE /api/auth/me/` · deactivates rather than erases |
| FR19 | Share Opportunities | Per-job share menu: WhatsApp and copy link |
| FR20 | Contact Support | `SupportTicket` · Help & Support screen, admin can resolve |
| FR21 | Career Assistant | Client-side answers in `views/seeker.tsx` — see note below |
| FR22 | Interview Feedback | `InterviewFeedback` · `POST /api/applications/{id}/feedback/` |
| FR24 | Usage Analytics & Reports | `/api/jobs/stats/` · employer and platform-wide views |
| FR26 | Multi-language Support | `i18n.tsx` · English and Arabic with right-to-left layout |
| FR27 | Candidate Rating | `Application.employer_rating` · `POST /api/applications/{id}/rate/` |
| FR30 | Download CV as PDF | `accounts/pdf.py` with ReportLab · `/api/resume/pdf/` |
| FR31 | Company Profile Pages | `/api/companies/{id}/` · `views/company.tsx` |
| FR32 | Feedback on Job Rejection | `decision_message` shown on the applicant's trail |
| FR34 | Custom Resume Templates | Three layouts: classic, modern, compact |

---

## Scoped

These five are working features, but narrower than the wording in Table 7.
State the limitation plainly rather than claiming the full requirement.

### FR23 — LinkedIn / GitHub Integration

**GitHub is fully implemented.** `accounts/github.py` reads a public profile
through GitHub's REST API — no key needed — and offers the languages and
repositories as resume content for the seeker to review before saving.

**LinkedIn is not.** Their API is restricted to approved partner applications,
which a student project cannot obtain. A LinkedIn profile URL is stored on the
seeker's profile as a link instead.

### FR25 — Live Video Interviews

Interviews are **scheduled** through `/api/interviews/schedule/`, and each one
gets a Jitsi Meet room link that both sides can join from the browser with no
account or installation. The applicant is notified with the time and the link.

Building video streaming itself (WebRTC signalling, media servers) is a project
of its own and was not attempted.

### FR28 — Real-time Job Alerts

When an administrator approves a posting, seekers who asked for alerts and
whose resume matches are notified **immediately**, in the same request. The
interface polls the unread count every 30 seconds, so an alert appears without
a reload.

This is polling, not server push. True push needs WebSockets and a channel
layer (Django Channels plus Redis), which this project deliberately avoids.

### FR29 — External Training Integration

Courses from Coursera and Udemy are listed with their provider and a link out;
`Course.source` distinguishes them, and registration is disabled for external
courses because enrolment happens on the other platform.

Neither Coursera nor Udemy publishes a free catalogue API, so the listings are
curated rather than synchronised.

### FR33 — Job Alerts via Email / SMS

**Email is fully implemented.** New-job alerts and the weekly summary
(`python manage.py send_weekly_summary`) are sent through Django's email
framework. Development uses the console backend, which prints messages to the
terminal; setting `MAILERS` to an SMTP backend is the only change needed to
deliver them for real.

**SMS is not implemented.** Every gateway able to deliver to Jordanian numbers
requires a paid account.

---

## A note on FR21

The Career Assistant answers from a small set of responses held in the
interface. There is no AI model and no assistant endpoint behind it. It was
left this way deliberately; do not describe it as artificial intelligence in
the report or the presentation.

The **match score** (FR11) is different: it is computed on the server from the
seeker's own resume, and is honest to describe as keyword-based matching.

---

## Corrections still needed in the report

- **Sections 2.1, 2.2 and 5.1** describe PHP, MySQL and Bootstrap. The project
  is React, Django and SQLite.
- **NFQ3** names bcrypt. Django uses PBKDF2 — salted and hashed, but a
  different algorithm.
- **Table 27** marks every test case as passing. TC-16 (load testing) and
  TC-17 (HTTPS) are still not implemented; the development server runs over
  HTTP and no load testing was carried out. TC-13, TC-14 and TC-19 are now
  genuinely implemented and covered by automated tests.
