import os
from dotenv import load_dotenv

load_dotenv()  # reads backend/.env into environment variables

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "")

# ---- Input limits (protect against abuse and big API bills) ----
MAX_PROMPT_LENGTH = int(os.getenv("MAX_PROMPT_LENGTH", "1500"))
MAX_INSTRUCTION_LENGTH = int(os.getenv("MAX_INSTRUCTION_LENGTH", "800"))
MAX_ERROR_LENGTH = int(os.getenv("MAX_ERROR_LENGTH", "2000"))
MAX_CODE_LENGTH = int(os.getenv("MAX_CODE_LENGTH", "60000"))        # per file
MAX_TOTAL_CODE_LENGTH = int(os.getenv("MAX_TOTAL_CODE_LENGTH", "120000"))
MAX_BODY_BYTES = int(os.getenv("MAX_BODY_BYTES", "400000"))          # whole request

RATE_LIMIT = os.getenv("RATE_LIMIT", "10/minute")

# Which frontend sites may call this backend (CORS)
ALLOWED_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
