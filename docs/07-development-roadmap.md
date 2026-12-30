# Development Roadmap

## Implemented foundation

- FastAPI app with CORS, exception handling, health checks, and `/api/v1` routers.
- SQLAlchemy models and Alembic initial migration.
- Career profile, jobs, matching, resumes, applications, companies, analytics, AI status, plugins, and settings APIs.
- Next.js dashboard with navigation and primary workflows.
- Docker Compose and environment examples.
- Backend pytest coverage for core workflows, URL safety, AI availability, and structured JSON extraction.

## Implemented hardening

- URL import now validates scheme, credentials, DNS-resolved addresses, private/reserved ranges, redirect targets, response size, and redirect count.
- Ollama provider supports model discovery, `/api/show` inspection, embeddings, structured JSON mode, bounded caching, configurable context/output limits, and graceful unavailable states.
- Resume optimization can use local AI for tailoring plans/drafts while rejecting drafts that introduce unsupported skills or contact emails.
- Job URL import has an AI-assisted preview endpoint that does not save until the user imports.

## Next hardening priorities

- Frontend component tests and production build verification on a Node-enabled machine.
- RSS/API job source adapters behind the existing plugin contract.
- Richer PDF/DOCX resume parsing and templated export layouts.
- Optional remote AI providers with explicit opt-in consent.
- Authentication if CareerOS is ever exposed beyond localhost.
- PostgreSQL compatibility testing and migration validation.
