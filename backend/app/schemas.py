"""Pydantic models = the contract of our API (validation happens automatically)."""
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app import config


class WebsiteCode(BaseModel):
    """The three parts of a website. Whitespace is NOT stripped: indentation matters in code."""
    html: str = Field(default="", max_length=config.MAX_CODE_LENGTH)
    css: str = Field(default="", max_length=config.MAX_CODE_LENGTH)
    js: str = Field(default="", max_length=config.MAX_CODE_LENGTH)

    @model_validator(mode="after")
    def check_code_is_usable(self):
        total = len(self.html) + len(self.css) + len(self.js)
        if total == 0:
            raise ValueError("Code is empty. Provide at least HTML, CSS or JS.")
        if total > config.MAX_TOTAL_CODE_LENGTH:
            raise ValueError(f"Code is too large ({total} characters). Maximum is {config.MAX_TOTAL_CODE_LENGTH}.")
        return self


# ---------- Requests ----------
class GenerateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    prompt: str = Field(..., min_length=10, max_length=config.MAX_PROMPT_LENGTH)


class RefineRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    code: WebsiteCode
    instruction: str = Field(..., min_length=3, max_length=config.MAX_INSTRUCTION_LENGTH)


class FixRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    code: WebsiteCode
    error_message: str = Field(..., min_length=3, max_length=config.MAX_ERROR_LENGTH)


# ---------- Responses ----------
class CodeResponse(BaseModel):
    success: bool = True
    code: WebsiteCode
    message: str = ""


class FixResponse(BaseModel):
    success: bool = True
    code: WebsiteCode
    explanation: str
