# Database Design

CareerOS uses SQLAlchemy models with Alembic migrations. SQLite is the default engine, but repositories and services avoid SQLite-specific business logic.

## Core tables

- `user_profiles` plus `education`, `experiences`, `projects`, `skills`, `certifications`
- `resumes` and `resume_versions`
- `jobs`, `job_sources`, `job_skills`, `job_matches`
- `companies`, `applications`, `application_activities`, `interviews`, `followups`
- `ai_analyses`, `user_preferences`, `plugin_configurations`

## Integrity rules

- Child profile records cascade with the profile.
- Resume versions cascade with resumes; applications can survive job deletion through nullable foreign keys.
- Job duplicates are prevented by `(source, source_posting_id)` and normalized title/company/location checks.
- Job matches are unique per job/profile pair.
- Resume versions are unique per `(resume_id, version_number)`.
- Application statuses are constrained to the `ApplicationStatus` enum; rejected/withdrawn applications cannot be moved back into the active pipeline.
- Status changes are persisted as `application_activities`.

## Migrations

Generate a migration after model changes:

```bash
cd apps/api
python -m alembic revision --autogenerate -m "describe change"
python -m alembic upgrade head
```
