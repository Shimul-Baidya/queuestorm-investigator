# OWNER: Shimul  ·  STATUS: live skeleton (Phase 0) — real reasoning swaps in via logic/ai_service.
# Routes + wiring only. The judge harness calls exactly two endpoints: GET /health, POST /analyze-ticket.
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import ai_service, safety
from app.schemas import TicketRequest, TicketResponse

app = FastAPI(title="QueueStorm Investigator", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.exception_handler(RequestValidationError)
async def on_validation_error(request, exc: RequestValidationError):
    # Spec §6.1: malformed input / invalid JSON / missing required fields -> 400, non-sensitive.
    return JSONResponse(
        status_code=400,
        content={"error": "invalid_request", "detail": "Malformed input or missing required fields."},
    )


@app.exception_handler(Exception)
async def on_unhandled_error(request, exc: Exception):
    # Never crash, never leak. Controlled, non-sensitive 500.
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "detail": "An internal error occurred."},
    )


@app.post("/analyze-ticket", response_model=TicketResponse)
def analyze_ticket(ticket: TicketRequest):
    # Spec §6.1: schema-valid but semantically invalid (empty complaint) -> 422.
    if not ticket.complaint or not ticket.complaint.strip():
        return JSONResponse(
            status_code=422,
            content={"error": "empty_complaint", "detail": "complaint must not be empty."},
        )

    safety.check_input(ticket)               # Ziad: input-side guardrails (Phase 1)
    raw = ai_service.analyze(ticket)         # Shimul: rules + drafting (never raises for model reasons)

    response = TicketResponse(ticket_id=ticket.ticket_id, **raw.model_dump())

    verdict = safety.check_output(response)  # Ziad: output-side guardrails (Phase 1)
    if verdict.redacted_text is not None:
        response.customer_reply = verdict.redacted_text
    if verdict.must_escalate:
        response.human_review_required = True

    return response
