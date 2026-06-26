# OWNER: Ziad  ·  STATUS: baseline (Phase 0) — Ziad tunes for <500MB and adds HEALTHCHECK.
# Fallback path only; primary submission is a live public URL.
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY samples ./samples

ENV PORT=8000
EXPOSE 8000

# Must bind 0.0.0.0; /health must be ready within 60s of start.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
