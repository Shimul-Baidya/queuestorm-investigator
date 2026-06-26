# QueueStorm Investigator

> OWNER: Sher (fill in during the round). Skeleton matches the required README sections
> from the Problem Statement §19. Keep it honest — judges read this for the manual review.

Internal support-agent copilot for a digital-finance platform. Receives one support ticket
plus recent transaction history and returns a structured, evidence-grounded, **safe** JSON
decision (`POST /analyze-ticket`).

## Tech Stack
- Backend: FastAPI + Uvicorn
- Validation: Pydantic v2 (strict output schema)
- Reasoning: deterministic rules (transaction matching, classification, routing)
- AI/model: Gemini 2.5 Flash — text drafting only (hybrid); rules own every scored field
- Deployment: <TODO: Render / Railway / Fly / EC2 — Ziad>

## Endpoints
- `GET /health` → `{"status":"ok"}`
- `POST /analyze-ticket` → structured decision JSON

## Setup
```bash
git clone <repo> && cd queuestorm
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill GEMINI_API_KEY only if USE_LLM=true
```

## Run locally
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Test
```bash
pytest -q
```

## Environment variables
See `.env.example` (names only). Real secrets go in the host platform's env, never in git.

## Sample request / response
See `samples/sample_01_request.json` and `samples/sample_01_response.json`.

## Evidence reasoning
<TODO: transaction matching, evidence_verdict logic, case classification, routing, severity, human review — Shimul>

## Safety logic
<TODO: PIN/OTP/password guardrail, no unauthorized refund/reversal promises, official-channel-only
replies, prompt-injection defense — Ziad>

## AI / MODELS
- Model: Gemini 2.5 Flash (`gemini-2.5-flash`) — drafts text fields only.
- Where it runs: Google AI API (external), team key via `GEMINI_API_KEY`.
- Why: low latency/cost to protect p95 ≤ 5s; reasoning stays deterministic.
- Fallback: on any LLM error/timeout/quota, a deterministic safe template is used (never 5xx).

## Known limitations
<TODO: be honest about edge cases and failure modes — Sher>

## No secrets / no real data
No real customer data (synthetic only). No secrets committed.
