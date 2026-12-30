# System Architecture

CareerOS is a modular monolith. The Next.js dashboard talks only to the FastAPI backend. The backend owns persistence, business rules, AI orchestration, document storage, and plugin execution.

## Layers

- `app/api/v1`: HTTP routers and request/response wiring.
- `app/services`: business workflows and orchestration.
- `app/repositories`: SQLAlchemy data-access boundaries.
- `app/models`: normalized SQLAlchemy entities.
- `app/schemas`: Pydantic API contracts.
- `app/plugins`: replaceable providers for AI, jobs, resumes, and companies.
- `app/utils`: text normalization, URL validation/resolution, DNS-pinned safe HTTP fetching, and safe file handling.

## Data flow

1. Frontend calls `/api/v1/*`.
2. Router validates input with Pydantic schemas.
3. Service applies business rules and calls repositories/plugins.
4. Repository persists through SQLAlchemy.
5. Response is serialized through Pydantic schemas, never raw ORM models.

## Local-first constraints

- SQLite is the default database; SQLAlchemy keeps PostgreSQL migration possible.
- Uploaded resumes and exports live under `data/uploads`.
- Ollama is the default AI provider and is health-checked before inference.
- External URL import is single-page, user-initiated, scheme/credential/DNS/IP validated, redirect-checked, size-limited, and pins the TCP connection to the validated addresses so DNS cannot rebind mid-request.
- Resume uploads verify extension, declared size, magic signatures for PDF/DOCX, and use collision-resistant filenames; failed database writes clean up the stored file.
