# OWNER: Ziad  ·  STATUS: stub (Phase 0) — Shimul scaffolded the seam; Ziad fills it in.
# Secrets come from environment variables ONLY. Never hardcode a real key here.
# (Kept dependency-free with os.getenv so the app boots even before deps are installed.)
import os


class Settings:
    # Model / AI
    model_name: str = os.getenv("MODEL_NAME", "gemini-2.5-flash")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    # USE_LLM stays "false" until Gemini drafting is wired + a key is present.
    # While false, ai_service uses the deterministic template fallback (safe, fast, free).
    use_llm: bool = os.getenv("USE_LLM", "false").lower() == "true"

    # Reliability knobs
    request_timeout_s: float = float(os.getenv("REQUEST_TIMEOUT_S", "25"))  # < 30s hard limit
    llm_timeout_s: float = float(os.getenv("LLM_TIMEOUT_S", "8"))
    port: int = int(os.getenv("PORT", "8000"))


settings = Settings()
