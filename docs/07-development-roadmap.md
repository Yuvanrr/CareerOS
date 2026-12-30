# Development Roadmap

## Implemented foundation

- FastAPI app with CORS, exception handling, health checks, and `/api/v1` routers.
- SQLAlchemy models and Alembic initial migration.
- Career profile, jobs, matching, resumes, applications, companies, analytics, AI status, plugins, and settings APIs.
- Next.js dashboard with navigation and primary workflows.
- Docker Compose and environment examples.
- Backend pytest coverage for core workflows, URL safety, AI availability, and structured JSON extraction.

## Implemented hardening

- URL import validates scheme, credentials, DNS-resolved addresses, private/reserved ranges, redirect targets, response size, redirect count, and pins the connection to validated IPs to reduce DNS-rebinding risk.
- Resume uploads verify file signatures, use collision-resistant filenames, clean up orphaned files after failures, extract DOCX tables, and handle encrypted/corrupt PDFs explicitly.
- Deterministic matching is `deterministic-v2`: skill aliases/canonicalization, verified-vs-self-reported evidence credit, validated normalized weights, deadline/salary/level checks, and clearer heuristic explanations.
- Application statuses are enum-validated; rejected/withdrawn records cannot be reopened, and `resume_version_id` references are checked.
- Ollama provider supports model discovery, `/api/show` inspection, embeddings, structured JSON mode, bounded caching keyed by generation settings, configurable context/output limits, and graceful unavailable states.
- Resume optimization can use local AI for tailoring plans/drafts while rejecting drafts that introduce unsupported skills or contact emails.
- Job URL import has an AI-assisted preview endpoint that does not save until the user imports.

## Next hardening priorities

- Frontend component tests and production build verification on a Node-enabled machine.
- RSS/API job source adapters behind the existing plugin contract.
- More resume section parsing and polished export templates beyond the current Markdown-aware PDF/DOCX export.
- Optional remote AI providers with explicit opt-in consent.
- Authentication if CareerOS is ever exposed beyond localhost.
- PostgreSQL compatibility testing and migration validation.
