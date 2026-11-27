"""Talks to Gemini and turns its (possibly messy) text into validated data.
Never trust the AI to return perfect JSON: we clean, parse, validate and retry."""
import json
import re

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import ValidationError

from app import config
from app.schemas import WebsiteCode

MAX_ATTEMPTS = 2


class AIServiceError(Exception):
    """An error we want to show to the user (with a safe message and HTTP status)."""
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
            http_options=types.HttpOptions(timeout=90_000),  # milliseconds
        )
    return _client


def _call_model(system: str, user_message: str) -> str:
    """One raw Gemini call. Returns text. Converts SDK errors to AIServiceError."""
    try:
        response = _get_client().models.generate_content(
            model=config.GEMINI_MODEL,
            contents=user_message,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",  # asks Gemini for JSON output
                temperature=0.6,
                max_output_tokens=16000,
            ),
        )
    except genai_errors.APIError as e:
        if e.code == 429:
            raise AIServiceError("The AI service is busy or its quota is used up. Try again shortly.", 429)
        if e.code in (400, 401, 403):
            raise AIServiceError("AI request was rejected. Check the API key and model name on the server.", 502)
        raise AIServiceError("The AI service had a problem. Please try again.", 502)
    except Exception:
        raise AIServiceError("Could not reach the AI service. Please try again.", 502)

    text = getattr(response, "text", None)
    if not text:
        raise AIServiceError("The AI returned no content (it may have been blocked). Try rephrasing.", 502)
    return text


def parse_ai_json(text: str) -> dict:
    """Clean and parse the model's text into a dict. Raises ValueError if impossible."""
    s = text.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)   # remove ```json fence
    s = re.sub(r"\s*```$", "", s)
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found")
    # strict=False tolerates raw newlines/tabs inside strings (common in code)
    data = json.loads(s[start:end + 1], strict=False)
    if not isinstance(data, dict):
        raise ValueError("JSON is not an object")
    return data


def _build_result(data: dict):
    """Validate shape: html/css/js must be strings; at least one non-empty."""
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
    """Call Gemini, parse and validate; retry once if the output is unusable.
    Returns (WebsiteCode, message)."""
    last_problem = ""
    for attempt in range(MAX_ATTEMPTS):
        msg = user_message
        if attempt > 0:  # on retry, remind the model about the format
            msg += "\n\nYour previous reply was not valid. Return ONLY one valid JSON object with html, css, js, message."
        text = _call_model(system, msg)
        try:
            return _build_result(parse_ai_json(text))
        except (ValueError, json.JSONDecodeError) as e:
            last_problem = str(e)
    raise AIServiceError("The AI returned an invalid response. Please try again.", 502)
