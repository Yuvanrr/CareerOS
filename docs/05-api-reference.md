# API Reference

Base URL: `/api/v1`

Interactive docs: `/docs` when the API is running.

## Profile

- `GET /profile` — get or create the local career profile.
- `PUT /profile` — update profile fields and managed collections.
- `POST /profile/import` — import AI-extracted profile data after confirmation.

## Jobs

- `GET /jobs` — paginated/filterable job list.
- `POST /jobs` — create a manual job and score it.
- `GET /jobs/{id}` — job detail with latest match.
- `PATCH /jobs/{id}` — update job fields/status/skills.
- `DELETE /jobs/{id}` — delete a job.
- `GET /jobs/matches` — paginated match scores.
- `POST /jobs/discover` — search local jobs and optionally import URLs.
- `POST /jobs/import-url` — import one public posting URL.
- `POST /jobs/import-url/preview` — fetch a posting and return an AI-assisted draft for review without saving.
- `POST /jobs/score-all` — rescore all jobs.

Job `status`, `employment_type`, and `experience_level` are validated against the backend enums; enum-like values may use underscores, spaces, or hyphens.

## Resumes

- `GET /resumes`, `POST /resumes` — list/upload. Uploads are limited by `CAREEROS_MAX_UPLOAD_MB`, allow PDF/DOCX/TXT/Markdown, verify PDF/DOCX signatures, and use collision-resistant stored filenames.
- `GET /resumes/{id}` — detail with versions.
- `POST /resumes/{id}/versions` — save a new editable version.
- `POST /resumes/versions/{id}/approve` — approve a draft.
- `POST /resumes/{id}/analyze` — ATS/completeness/keyword analysis.
- `POST /resumes/{id}/optimize` — create a job-specific draft with suggestions, optional AI plan, and factual guardrails.
- `GET /resumes/{id}/export?format=pdf|docx|txt` — export a version.

## Applications

- `GET /applications`, `POST /applications`
- `GET /applications/kanban`
- `GET/PATCH /applications/{id}`
- `POST /applications/{id}/activities|interviews|followups`

Application `status` must be one of `interested`, `shortlisted`, `preparing`, `applied`, `assessment`, `interview`, `offer`, `rejected`, `withdrawn`, or `archived`. Rejected/withdrawn applications cannot be reopened; create a new application instead.

## Companies

- `GET/POST /companies`, `GET/PATCH /companies/{id}`
- `POST /companies/{id}/research` — evidence bundle plus optional AI summary.

## Analytics, AI, plugins, settings

- `GET /analytics/overview`
- `GET /ai/status`, `GET /ai/models`, `POST /ai/complete`
- `GET /plugins`, `POST /plugins/{id}/health`, `PUT /plugins/{id}/config`
- `GET /settings`, `PUT /settings/preferences/{key}`, `GET /settings/export`, `DELETE /settings/data?confirm=true`
