# File ownership & merge rules

One repo, strict ownership → near-zero merge conflicts. Don't edit a file you don't own
without pinging the owner first.

| Area | Owner | Files |
|---|---|---|
| Backend / API / reasoning | **Shimul** | `app/main.py`, `app/schemas.py`, `app/ai_service.py`, `app/logic.py` |
| Deployment / security | **Ziad** | `app/safety.py`, `app/config.py`, `app/middleware.py`, `Dockerfile`, `.env.example`, deploy config |
| Code quality / testing / docs | **Sher** | `tests/`, `README.md`, `samples/`, `requirements.txt` |

**Shared files (announce in group chat before editing):** `app/schemas.py` (FROZEN — team sign-off), `requirements.txt` (append-only).

**Frozen seam signatures** (code against these, never wait):
- `logic.decide(ticket) -> RuleDecision`
- `ai_service.analyze(ticket) -> RawAnalysis`   *(never raises for model reasons; falls back to template)*
- `safety.check_input(ticket) -> SafetyVerdict`
- `safety.check_output(response) -> SafetyVerdict`
- `safety.redact(text) -> str`
- `config.settings.{model_name, gemini_api_key, use_llm, request_timeout_s, llm_timeout_s, port}`

**Git:** `main` → `integration` → `feat/backend` (Shimul), `feat/security` (Ziad), `feat/testing` (Sher).
Branch from `integration`, merge back into `integration` every 30–45 min. Deploy from `integration`. Promote to `main` only when green + deployed.
