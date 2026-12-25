from functools import lru_cache

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sarvamai import SarvamAI

from .config import get_settings
from .intent import IntentError, IntentExtractor
from .problems import PROBLEMS, Problem
from .schemas import IntentRequest, IntentResponse

app = FastAPI(title="LogicLens AI", version="0.1.0")


@lru_cache
def get_extractor() -> IntentExtractor:
    settings = get_settings()
    key = settings.sarvam_api_key.get_secret_value()
    if not key:
        raise IntentError(503, "SARVAM_API_KEY is not configured on the server.")
    return IntentExtractor(
        SarvamAI(api_subscription_key=key),
        settings.sarvam_chat_model,
        settings.sarvam_timeout_seconds,
    )


@app.exception_handler(IntentError)
def handle_intent_error(_: Request, error: IntentError) -> JSONResponse:
    return JSONResponse(status_code=error.status_code, content={"detail": error.message})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/problems")
def list_problems() -> list[Problem]:
    return list(PROBLEMS.values())


@app.post("/api/v1/intent")
def extract_intent(
    body: IntentRequest, extractor: IntentExtractor = Depends(get_extractor)
) -> IntentResponse:
    """Convert a student's explanation into their intended algorithm."""
    problem = PROBLEMS.get(body.problem_id)
    if problem is None:
        raise IntentError(404, "Unknown problem_id.")
    return extractor.extract(problem, body.explanation)
