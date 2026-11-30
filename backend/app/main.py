import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded

from app import config
from app.gemini_service import AIServiceError
from app.limiter import limiter
from app.routes import website

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("prompt2web")

app = FastAPI(title="Prompt2Web API",
              description="Generates HTML, CSS and JS websites from prompts using Gemini.",
              version="1.0.0")
app.state.limiter = limiter

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"success": False, "error": message})


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > config.MAX_BODY_BYTES:
        return error(413, "Request is too large.")
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = ".".join(str(p) for p in first["loc"] if p != "body")
    msg = first["msg"].removeprefix("Value error, ")
    return error(422, f"{field}: {msg}" if field else msg)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return error(429, "Too many requests. Please wait a minute and try again.")


@app.exception_handler(AIServiceError)
async def ai_error_handler(request: Request, exc: AIServiceError):
    return error(exc.status_code, exc.message)


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    log.exception("Unexpected error")
    return error(500, "Something went wrong on the server.")


@app.get("/health")
def health_check():
    return {"status": "ok", "api_key_configured": bool(config.GEMINI_API_KEY), "model": config.GEMINI_MODEL}


app.include_router(website.router)

# MUST stay last: serves the landing page at "/" without hiding the API routes above.
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    log.warning("Frontend folder not found at %s; only the API is served.", FRONTEND_DIR)