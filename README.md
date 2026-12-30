# Trace Notes Full-Stack MVP

Trace Notes is a responsive React and FastAPI application based on the supplied lecture and meeting intelligence briefs. It includes persistent login, workspace isolation, consent records, durable browser recording, source-linked transcript Q&A, data rights, bilingual navigation, static public/legal pages, and installable PWA assets.

## Honest scope

The local features are runnable. External speech-to-text, document parsing, LLM, billing, and production email providers are not bundled. Uploaded or recorded content remains **Awaiting provider** until one is configured; the application does not invent transcripts or summaries.

The API-key credential mechanism is an evaluation scaffold. Credentials are hashed in the database and persisted in browser local storage so users can log back in, but production should use secure HttpOnly server-managed sessions or a reviewed identity provider.

## Requirements

- Node.js 20+
- npm 10+
- Python 3.12+

## Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

API documentation: `http://localhost:8000/docs`

Development account:

- Email: `camille@example.test`
- Password: `demo-password-2026`
- Evaluation key: `demo-local-key`

Demo data is seeded only in development/test mode. Production refuses to start with demo seeding or the default live-token secret.

## Frontend setup

```bash
cp .env.example .env.local
npm install
npm run dev
```

The build generates canonical URLs, JSON-LD, sitemap, robots policy, and static legal pages from environment values. Set `VITE_SITE_BASE_URL`, controller contact, DPC registration, and processor information before a public deployment.

## Validation

```bash
cd backend
pytest -q

cd ..
npm run lint
npm run build
```

## Implemented features

- Sign-up, email-verification scaffold, login, persistent credential, credential rotation, and logout
- Hashed passwords and API credentials
- Login/sign-up/trial rate limits
- Student and Professional workspace switching with isolated data and metering
- English/French public navigation and authenticated application navigation
- Explicit recording/upload consent with timestamp and policy version
- Browser microphone capture with IndexedDB buffering and idempotent chunk uploads
- Interrupted recording banner, resume flow, discard/finalize flow, and server-derived duration
- Server-side usage events and workspace credit updates
- Transcript search/editing, cited Q&A, title/tags, text/JSON exports
- Full ZIP account export and account deletion, including uploaded files and recording folders
- Configurable legal controller, contact, DPC status, processors, canonical URL, sitemap, robots, and JSON-LD
- Self-hosted Inter, dark mode, keyboard tabs, focus-managed dialogs, semantic tables, skip links, and reduced motion

## Production checklist

Before launch, replace SQLite and local storage with managed PostgreSQL and encrypted object storage; add migrations, malware/MIME validation, a worker queue, real provider adapters, verified email delivery, secure HttpOnly authentication, CSRF controls, TLS, distributed rate limiting, audit logs, tracing, backups, and reviewed legal text. Run a formal WCAG 2.2 AA audit and qualified privacy/legal review.

## Update: AI processing
Set `AI_API_KEY` in `backend/.env` (OpenAI-compatible API) and install ffmpeg. Name that provider in `VITE_PROCESSORS` so the privacy page is accurate.
This replaces the "providers are not bundled" and demo-seeding notes above; set `SEED_DEMO_DATA=true` only for local demos.
Not done: HttpOnly cookie sessions, verification email delivery, durable job queue. Not tested against a live AI provider or a real phone.

## Recent updates & current status

- **Split STT / LLM provider support:** Added optional `STT_API_KEY` and `STT_BASE_URL` in `backend/app/config.py` and `backend/app/processing.py` so audio transcription (`/audio/transcriptions`) and text generation (`/chat/completions`) can use separate OpenAI-compatible providers (e.g. Groq `whisper-large-v3` for STT and `openai/gpt-oss-120b` for LLM, with `as_prompt` capped at 18,000 characters for free-tier payload limits).
- **UI & accessibility fixes:**
  - Added password visibility toggle (`Eye` / `EyeOff`) on Login and Sign-up forms (`src/components/PublicPages.jsx`).
  - Fixed Sign-up radio button sizing, auth/settings/processing button spacing, mobile bottom-nav font size (14 px), `<select>` focus-visible ring, and settings toggle switch alignment (`src/styles.css`, `src/components/ProcessingView.jsx`).
  - Formatted monthly usage time in seconds/minutes (`s`, `min`, `h min`) instead of decimal hours (`src/components/Dashboard.jsx`).
  - Added automatic 4-second polling on the Dashboard (`src/App.jsx`) and optimistic `Processing` state on retry (`src/components/ProcessingView.jsx`) so status updates appear without manual page refreshes.
  - Added KaTeX math (`$...$`, `$$...$$`, `\(...\)`, `\[...\]`) and code block/inline code rendering (`src/components/FormattedText.jsx`) in session summaries.
- **Current status:** `ffmpeg` is installed, `SEED_DEMO_DATA=false` for clean testing, `npm run lint` and `npm run build` pass, and `pytest -q` passes. Live streaming STT during recording still requires a WebSocket STT provider; batch transcription runs after stopping recording.

