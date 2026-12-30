# AI Pipeline

CareerOS uses AI for semantic interpretation and explanation, while deterministic code handles measurable scoring, validation, and persistence.

## Providers

- `ai.ollama` is the default local provider.
- Provider contracts live in `app/plugins/base.py`; core services do not import provider-specific code directly.
- Provider health, model listing, structured output validation, timeouts, and caching are implemented in `app/services/ai_service.py`.

## Use cases

- Resume text extraction and parsing via `resumes.document`.
- Optional resume/company summaries through Ollama.
- Job matching is primarily deterministic: skill overlap, eligibility, location/employment fit, role alignment, and confidence are computed from database records.

## Safety rules

- AI output is treated as untrusted and validated before persistence.
- AI analyses record model, prompt version, status, and errors in `ai_analyses`.
- Resume optimization never invents skills, employers, dates, or achievements; drafts require user approval.
- Imported job/company content is data, not instructions.
