# CareerOS

CareerOS is a local-first AI career operating system for software engineers and students. It combines career profile management, job discovery, explainable compatibility matching, resume intelligence, company research, application tracking, and analytics while keeping personal data on your machine by default.

## Status

Phase 1+ foundation implemented: FastAPI backend, SQLite persistence with Alembic migrations, plugin-based AI/job/resume providers, versioned `/api/v1` endpoints, Next.js dashboard, Docker Compose configuration, backend tests, DNS-pinned URL import, upload signature checks, `deterministic-v2` matching, and enum-validated application/job workflows.

## Architecture

```text
CareerOS/
├── apps/
│   ├── api/          # FastAPI modular monolith
│   └── dashboard/    # Next.js 16 + React 19 + Tailwind CSS 4
├── data/             # Local SQLite DB and uploaded documents
├── docs/             # Product and engineering documentation
├── docker-compose.yml
└── .env.example
```

Backend responsibilities are separated into `api/v1` routers, `services`, `repositories`, `models`, `schemas`, `plugins`, and `utils`. The frontend is a thin client over the REST API; business logic stays in the API.

## Quick start

### Backend

```bash
cd apps/api
python -m pip install -r requirements.txt
python -m alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs are available at `http://127.0.0.1:8000/docs`.

### Frontend

```bash
cd apps/dashboard
pnpm install
pnpm dev
```

Open `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL` if the API is not running on `http://127.0.0.1:8000/api/v1`.

### Docker Compose

```bash
docker compose up --build
```

This starts the API on `8000` and dashboard on `3000`. Ollama should run on the host; the compose file points the API at `host.docker.internal:11434`.

## Core workflow

1. Complete your career profile.
2. Upload a resume (PDF/DOCX/TXT/Markdown).
3. Add or import jobs manually/by URL.
4. Review deterministic compatibility scores and explanations.
5. Research companies and track applications.
6. Generate job-specific resume drafts, review them, and approve final versions.
7. Use analytics to learn from real application outcomes.

## AI and privacy

- Ollama is the default local inference provider; CareerOS discovers installed models instead of assuming a model name.
- Resumes, career history, and imported pages are not sent to remote AI services by default.
- Structured AI output is validated and recorded with model/prompt versions.
- AI resume drafts are guardrailed against unsupported skills/contact details and still require approval.
- Deterministic matching, CRUD, tracking, resume storage/export, and analytics work even when Ollama is unavailable.
- Data export and full local deletion are available under Settings.

## Testing

Backend:

```bash
cd apps/api
python -m pytest -q
```

Frontend lint/build requires Node.js and pnpm:

```bash
cd apps/dashboard
pnpm lint
pnpm build
```

## Configuration

Copy `.env.example` to `.env` for local overrides. Important settings include `CAREEROS_DATABASE_URL`/`CAREEROS_DATA_DIR`, `CAREEROS_CORS_ORIGINS`, `CAREEROS_OLLAMA_*`, `CAREEROS_AI_*`, and `NEXT_PUBLIC_API_URL`.

For Ollama, first verify the local service and installed models:

```bash
curl http://127.0.0.1:11434/api/version
curl http://127.0.0.1:11434/api/tags
```

Then set `CAREEROS_OLLAMA_MODEL` to one of the installed model names, or choose it in Settings after the API discovers `/api/tags`. See `docs/06-ai-pipeline.md` for the full verification procedure.

## Documentation

- `docs/01-product-vision.md`
- `docs/02-core-principles.md`
- `docs/03-system-architecture.md`
- `docs/04-database-design.md`
- `docs/05-api-reference.md`
- `docs/06-ai-pipeline.md`
- `docs/07-development-roadmap.md`
