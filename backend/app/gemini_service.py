"""Talks to Gemini and turns its (possibly messy) text into validated data."""
import json
import logging
import re
import time

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from app import config
from app.schemas import WebsiteCode

log = logging.getLogger("prompt2web")
MAX_ATTEMPTS = 2


class AIServiceError(Exception):
    """An error we show to the user (safe message + HTTP status)."""
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


_client = None


def _get_client():
    global _client
    if _client is None:
        if not config.GEMINI_API_KEY:
            raise AIServiceError("Server is missing GEMINI_API_KEY.", 500)
        _client = genai.Client(
            api_key=config.GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=90_000),
        )
    return _client


def _call_model(system: str, user_message: str) -> str:
    """One Gemini call. Retries on temporary errors, then tries the fallback model."""
    models = [config.GEMINI_MODEL]
    fb = getattr(config, "GEMINI_FALLBACK_MODEL", "")
    if fb and fb != config.GEMINI_MODEL:
        models.append(fb)

    last_error = None
    for model in models:
        for attempt in range(3):
            try:
                response = _get_client().models.generate_content(
                    model=model,
                    contents=user_message,
                    config=types.GenerateContentConfig(
                        system_instruction=system,
                        response_mime_type="application/json",
                        temperature=0.6,
                        max_output_tokens=16000,
                    ),
                )
                text = getattr(response, "text", None)
                if not text:
                    raise AIServiceError(
                        "The AI returned no content (it may have been blocked). Try rephrasing.", 502)
                log.info("Gemini OK with model %s", model)
                return text
            except genai_errors.APIError as e:
                log.warning("Gemini %s failed (status=%s), attempt %d", model, e.code, attempt + 1)
                last_error = e
                if e.code in (500, 503, 504):
                    time.sleep(2 * (attempt + 1))
                    continue
                break
            except AIServiceError:
                raise
            except Exception:
                log.exception("Could not reach Gemini service")
                raise AIServiceError("Could not reach the AI service. Please try again.", 502)

    code = getattr(last_error, "code", None)
    if code == 429:
        raise AIServiceError("The AI service is busy or its quota is used up. Try again shortly.", 429)
    if code == 404:
        raise AIServiceError("The configured Gemini model is unavailable. Update GEMINI_MODEL in the backend settings.", 502)
    if code in (400, 401, 403):
        raise AIServiceError("AI request was rejected. Check the API key and model name on the server.", 502)
    raise AIServiceError("The AI service is busy right now. Please try again in a minute.", 503)


def parse_ai_json(text: str) -> dict:
    s = text.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s*```$", "", s)
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found")
    data = json.loads(s[start:end + 1], strict=False)
    if not isinstance(data, dict):
        raise ValueError("JSON is not an object")
    return data


def _build_result(data: dict):
    parts = {}
    for key in ("html", "css", "js"):
        value = data.get(key, "")
        parts[key] = value if isinstance(value, str) else ""
    message = data.get("message", "")
    message = message.strip() if isinstance(message, str) else ""
    try:
        code = WebsiteCode(**parts)
    except ValidationError:
        raise ValueError("code failed validation")
    return code, message


def run_ai(system: str, user_message: str):
    """Call Gemini, parse and validate; retry once if the output is unusable."""
    for attempt in range(MAX_ATTEMPTS):
        msg = user_message
        if attempt > 0:
            msg += "\n\nYour previous reply was not valid. Return ONLY one valid JSON object with html, css, js, message."
        text = _call_model(system, msg)
        try:
            return _build_result(parse_ai_json(text))
        except (ValueError, json.JSONDecodeError):
            continue
    raise AIServiceError("The AI returned an invalid response. Please try again.", 502)