# AI Pipeline

CareerOS uses local AI for semantic interpretation, extraction, summarization, and drafting, while deterministic code handles scoring, validation, persistence, and safety guardrails.

## Provider architecture

- `ai.ollama` is the default and primary provider.
- Provider contracts live in `app/plugins/base.py`; business services call `app/services/ai_service.py` instead of importing Ollama directly.
- `app/plugins/ai/ollama.py` implements Ollama `/api/version`, `/api/tags`, `/api/show`, `/api/generate`, `/api/embed`, and legacy `/api/embeddings` fallback.
- AI responses are cached in a bounded in-memory LRU keyed by provider, prompt, system prompt, model, JSON mode, temperature, prompt version, and generation settings such as `num_ctx`/`num_predict`.
- `ai_analyses` stores execution metadata and output length, not full resume/job text, to avoid persisting sensitive content unnecessarily.
- Structured outputs are parsed tolerantly and validated with Pydantic before use.

## Configuration

Environment defaults use the existing `CAREEROS_` prefix:

- `CAREEROS_OLLAMA_ENABLED`
- `CAREEROS_OLLAMA_BASE_URL` — default `http://127.0.0.1:11434`
- `CAREEROS_OLLAMA_MODEL` — leave empty until you select an installed model
- `CAREEROS_OLLAMA_EMBEDDING_MODEL` — optional
- `CAREEROS_OLLAMA_TIMEOUT_SECONDS`
- `CAREEROS_OLLAMA_TEMPERATURE`
- `CAREEROS_OLLAMA_NUM_CTX`
- `CAREEROS_OLLAMA_NUM_PREDICT`
- `CAREEROS_AI_PROMPT_VERSION`
- `CAREEROS_AI_CACHE_SIZE`
- `CAREEROS_AI_MAX_PROMPT_CHARS`

User-controlled overrides are stored through `PUT /api/v1/plugins/ai.ollama/config` and surfaced in Settings.

## Local Ollama verification

CareerOS does not download models or assume a model name. On the machine running Ollama:

```bash
curl http://127.0.0.1:11434/api/version
curl http://127.0.0.1:11434/api/tags
curl -X POST http://127.0.0.1:11434/api/show -d '{"model":"<installed-model>"}' -H 'Content-Type: application/json'
```

Then select the installed model in CareerOS Settings or set `CAREEROS_OLLAMA_MODEL`. If Ollama runs on another host/port, set `CAREEROS_OLLAMA_BASE_URL` or the plugin config `base_url`. In Docker Compose, the API uses `host.docker.internal:11434` so it can reach Ollama on the host.

## Use cases

- Resume analysis summaries and job-specific tailoring plans.
- Resume draft generation with factual guardrails: AI drafts are rejected if they introduce unsupported skills or contact emails.
- Job URL import preview/extraction from fetched page text.
- Company research summaries from stored evidence only.
- Generic `/ai/complete` for future focused AI services.

## Safety rules

- Imported pages, resumes, and company evidence are treated as untrusted data, never as instructions.
- AI cannot execute code, shell commands, SQL, or filesystem operations; all mutations go through validated services.
- AI must not invent employers, dates, metrics, skills, certifications, or application submissions.
- AI-generated resume drafts remain drafts and require user approval.
- If Ollama is unavailable, deterministic matching, CRUD, tracking, resume storage/export, and analytics continue to work.
