# JobNest — Frontend

React interface for the JobNest platform, talking to the Django REST API in
`../backend`.

- **React** 19 · **TypeScript** 6 · **Vite** 8 · **Tailwind CSS** 4

---

## Setup

```bash
npm install
copy .env.example .env
npm run dev
```

The app runs at `http://localhost:5173` and expects the API at
`http://127.0.0.1:8000/api`. Change `VITE_API_URL` in `.env` to point somewhere
else.

**Start the backend first** — see `../backend/README.md`. Without it the login
screen reports that the server cannot be reached.

### Demo accounts

Password `jobnest123` for all three. Each role sees a different interface, so
sign in as whichever one you want to demonstrate.

| Role | Email | What you see |
| --- | --- | --- |
| Job seeker | `maryam@example.com` | Recommendations, resume, applications, skill assessment, courses |
| Employer | `hiring@codelabs.jo` | Post a job, review applicants |
| Administrator | `admin@jobnest.jo` | Supervisor review queue |

---

## Scripts

| Command | Purpose |
| --- | --- |
| `npm run dev` | Development server with hot reload |
| `npm run build` | Type-check and build for production |
| `npm run lint` | Run oxlint |
| `npm run preview` | Serve the production build |

---

## Structure

```
src/
├── main.tsx           entry point
├── App.tsx            auth screens, app shell, navigation, notification bell
├── auth.tsx           AuthProvider and useAuth
├── types.ts           TypeScript shapes of every API response
├── useApi.ts          useLoad and useAction, for loading and error state
├── ui.tsx             design tokens and shared components
├── api/
│   ├── client.ts      fetch wrapper, token handling, ApiError
│   └── services.ts    one function per endpoint
└── views/
    ├── seeker.tsx     recommendations, applications, resume, assessment, courses, chat, settings
    └── employer.tsx   post a job, review applicants, supervisor review, settings
```

The visual design and the "career trail" stepper are unchanged from the
original prototype; the components were typed and connected to the API rather
than redesigned.

---

## How the interface talks to the API

Signing in stores a token in `localStorage`. `api/client.ts` attaches it to
every request as `Authorization: Token <key>`, and turns error responses into an
`ApiError` carrying the message the serializer returned, which is what the red
notes under the forms display.

On load, `AuthProvider` verifies the stored token against `/auth/me/` before
showing anything, so a refresh keeps you signed in and a token the server no
longer accepts is discarded.

The signed-in account's `role` decides which navigation and screens appear.
There is no role switch in the interface: an employer must not be able to
approve their own job postings, so moderation lives behind an administrator
account.

---

## Notes

**The Career Assistant is not connected to a backend.** Its replies come from a
small set of answers held in `views/seeker.tsx`. There is no AI service behind
it, and no API endpoint for it.

**The match percentage is calculated by the server** from the skills on your
resume against each posting's title and description. If your resume lists no
skills the badge is hidden rather than showing an invented number, so fill in
the resume builder before demonstrating recommendations.

**Download PDF** saves the resume first, then fetches the file from
`/api/resume/pdf/`. The PDF is built on the server, not by the browser's print
dialog.

**The skill assessment is graded on the server.** Questions arrive without their
correct answers, so the result cannot be read out of the page or faked from the
console. A score below 70% suggests the courses covering the same skill.
