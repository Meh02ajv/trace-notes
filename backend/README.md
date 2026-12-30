# Trace Notes Backend

FastAPI backend providing sign-up, login, credential rotation, email-verification scaffolding, workspace isolation, consent records, bounded uploads, durable live-recording intake, source-linked retrieval, usage metering, complete data export, and account deletion.

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Swagger UI: `http://localhost:8000/docs`

Development account:

- Email: `camille@example.test`
- Password: `demo-password-2026`
- API key: `demo-local-key`

## Authentication

Passwords use PBKDF2-SHA256 with unique salts. API credentials are random and stored only as SHA-256 hashes. Login rotates the credential; logout invalidates it. Sign-up returns a verification token only in development/test mode. Connect the verification endpoint to a production email provider before launch.

The current API-key transport is intended for local evaluation. Production should use secure HttpOnly cookies, CSRF controls, short session expiry, device/session management, and a reviewed identity provider.

## Environment safety

Production startup fails if demo seeding is enabled or the default live-token secret remains unchanged.

```env
ENVIRONMENT=production
SEED_DEMO_DATA=false
LIVE_TOKEN_SECRET=<long-random-secret>
DATABASE_URL=<managed-postgresql-url>
CORS_ORIGINS=https://your-domain.example
SITE_BASE_URL=https://your-domain.example
CONTROLLER_NAME=<legal-controller-name>
CONTROLLER_EMAIL=<privacy-contact>
DPC_REGISTRATION_NUMBER=<registration-number>
```

## Recording integrity

The browser writes each MediaRecorder chunk to IndexedDB before upload. Chunk uploads are idempotent by session and sequence. The backend accepts chunks only for an owned active recording. Stop derives billable duration from acknowledged server chunks, updates workspace usage, and changes state to `Awaiting provider`. Unclean navigation marks a session `Interrupted`; the owner may resume or finalize it.

## Abuse controls

Sign-up, login, and anonymous trial uploads have in-memory IP rate limits. Replace these with a distributed store such as Redis for multi-instance production deployments.

## Data rights

`GET /api/data-export` returns a ZIP containing profile, settings, workspaces, sessions, transcripts, and outputs. `DELETE /api/account` requires typed confirmation and removes database records, uploaded source files, and live-recording directories.

## Tests

```bash
pytest -q
```

Tests cover credential hashing, sign-up, verification, persistent login, logout invalidation, real cross-user isolation, rate limits, transcript search, exports, recording interruption/resume, idempotent chunks, server-derived metering, and deletion.
