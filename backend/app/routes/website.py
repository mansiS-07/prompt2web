from fastapi import APIRouter, Request

from app import config, prompts
from app.gemini_service import run_ai
from app.limiter import limiter
from app.schemas import (CodeResponse, FixRequest, FixResponse,
                         GenerateRequest, RefineRequest)

router = APIRouter()


# NOTE: slowapi requires the parameter to be named `request`.
@router.post("/generate", response_model=CodeResponse)
@limiter.limit(config.RATE_LIMIT)
def generate(request: Request, body: GenerateRequest):
    code, message = run_ai(prompts.GENERATE_SYSTEM, prompts.generate_user_message(body.prompt))
    return CodeResponse(code=code, message=message or "Website generated.")


@router.post("/refine", response_model=CodeResponse)
@limiter.limit(config.RATE_LIMIT)
def refine(request: Request, body: RefineRequest):
    code, message = run_ai(prompts.REFINE_SYSTEM, prompts.refine_user_message(body.code, body.instruction))
    return CodeResponse(code=code, message=message or "Changes applied.")


@router.post("/fix", response_model=FixResponse)
@limiter.limit(config.RATE_LIMIT)
def fix(request: Request, body: FixRequest):
    code, message = run_ai(prompts.FIX_SYSTEM, prompts.fix_user_message(body.code, body.error_message))
    return FixResponse(code=code, explanation=message or "The code was corrected.")
