# OWNER: Ziad  ·  STATUS: stub (Phase 0) — baseline error handling currently lives in main.py.
# Phase 1 TODO (Ziad): move/extend here —
#   - per-request timeout guard (must complete < 30s; aim p95 <= 5s)
#   - security headers + request-id logging (no secrets, no stack traces in logs)
#   - optional lightweight rate limiting
# Expose `def install(app): ...` and call it from main.py once implemented.
