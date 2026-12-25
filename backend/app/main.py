from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from sarvamai import SarvamAI

from .audio import MAX_BYTES, demuxer_for, prepare_audio
from .config import get_settings
from .errors import ServiceError
from .intent import IntentExtractor
from .problems import PROBLEMS, Problem
from .schemas import IntentRequest, IntentResponse, SpeechLanguage, TranscriptResponse
from .transcription import Transcriber

STATIC = Path(__file__).parent / "static"

app = FastAPI(title="LogicLens AI", version="0.2.0")


@lru_cache
def get_client() -> SarvamAI:
    key = get_settings().sarvam_api_key.get_secret_value()
    if not key:
        raise ServiceError(
            503, "SARVAM_API_KEY is not configured on the server.", "not_configured"
        )
    return SarvamAI(api_subscription_key=key)


def get_extractor() -> IntentExtractor:
    settings = get_settings()
    return IntentExtractor(
        get_client(), settings.sarvam_chat_model, settings.sarvam_timeout_seconds
    )


def get_transcriber() -> Transcriber:
    settings = get_settings()
    return Transcriber(
        get_client(), settings.sarvam_speech_model, settings.sarvam_timeout_seconds
    )


@app.exception_handler(ServiceError)
def handle_service_error(_: Request, error: ServiceError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={"detail": error.message, "code": error.code},
    )


async def read_audio(request: Request) -> bytes:
    """Read the body into memory, stopping as soon as it is too large.

    A multipart upload would be spooled to a temporary file, so the recording is
    sent as the raw request body instead.
    """
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > MAX_BYTES:
            raise ServiceError(
                413, f"Keep the recording under {MAX_BYTES // 2**20} MB.", "too_large"
            )
    return bytes(data)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/problems")
def list_problems() -> list[Problem]:
    return list(PROBLEMS.values())


_AUDIO_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            kind: {"schema": {"type": "string", "format": "binary"}}
            for kind in ("audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/wav")
        },
    }
}


@app.post("/api/v1/transcriptions", openapi_extra=_AUDIO_BODY)
async def transcribe(
    request: Request,
    response: Response,
    language: SpeechLanguage | None = None,
    transcriber: Transcriber = Depends(get_transcriber),
) -> TranscriptResponse:
    """Transcribe a recording of up to 30 seconds, sent as the request body.

    The transcript is for the student to review. It is not passed on to intent
    extraction, and the recording is not stored.
    """
    demuxer = demuxer_for(request.headers.get("content-type"))
    data = await read_audio(request)

    def work() -> TranscriptResponse:
        return transcriber.transcribe(prepare_audio(data, demuxer), language)

    response.headers["Cache-Control"] = "no-store"
    return await run_in_threadpool(work)


@app.post("/api/v1/intent")
def extract_intent(
    body: IntentRequest, extractor: IntentExtractor = Depends(get_extractor)
) -> IntentResponse:
    """Convert a typed or confirmed spoken explanation into the intended algorithm."""
    problem = PROBLEMS.get(body.problem_id)
    if problem is None:
        raise ServiceError(404, "Unknown problem_id.", "unknown_problem")
    return extractor.extract(problem, body.explanation)


@app.get("/voice-test", include_in_schema=False)
def voice_test() -> FileResponse:
    return FileResponse(STATIC / "voice-test.html")
