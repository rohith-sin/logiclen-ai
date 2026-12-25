import hmac
import json
import logging
import math
from functools import lru_cache

from fastapi import Depends, FastAPI, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sarvamai import SarvamAI

from .audio import MAX_BYTES, demuxer_for, prepare_audio
from .comparison import ComparisonReport, NotReady, Replay, compare, replay
from .config import get_settings
from .errors import ServiceError
from .execution import ExecutionResult, execute
from .feedback import Feedback, Speaker, write_script
from .intent import IntentExtractor
from .limits import limit_feedback, limit_runs, limit_sarvam, limits, refuse_other_sites
from .misconceptions import IDEAS, Classifier, Misconceptions
from .problems import PROBLEMS, Problem
from .schemas import (
    CompareRequest,
    ExecuteRequest,
    FeedbackRequest,
    IntendedAlgorithm,
    IntentRequest,
    IntentResponse,
    MisconceptionRequest,
    ReplayRequest,
    SpeechLanguage,
    TranscriptResponse,
)
from .transcription import Transcriber
from .usage import StoreUnavailable

logger = logging.getLogger(__name__)

app = FastAPI(title="LogicLens AI", version="0.8.0", dependencies=[Depends(refuse_other_sites)])
app.add_middleware(GZipMiddleware, minimum_size=2000)  # traces are long and repetitive
if origins := get_settings().origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )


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


def get_classifier() -> Classifier:
    return Classifier(get_client(), get_settings().sarvam_decision_model)


@lru_cache
def get_speaker() -> Speaker:
    """One speaker for the whole server, because it remembers what it has said."""
    settings = get_settings()
    return Speaker(
        get_client(),
        settings.sarvam_translate_model,
        settings.sarvam_voice_model,
        settings.sarvam_timeout_seconds,
    )


@app.exception_handler(ServiceError)
def handle_service_error(_: Request, error: ServiceError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={"detail": error.message, "code": error.code},
        headers={"Retry-After": str(error.retry_after)} if error.retry_after else None,
    )


@app.exception_handler(RequestValidationError)
def handle_invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
    """Says which part is wrong. What was sent is not repeated."""
    first = error.errors()[0]
    place = ".".join(str(part) for part in first["loc"] if part != "body")
    return JSONResponse(
        status_code=422,
        content={
            "detail": f"This request is not valid{f' ({place})' if place else ''}: {first['msg']}.",
            "code": "invalid_request",
        },
    )


def too_large() -> ServiceError:
    return ServiceError(413, f"Keep the recording under {MAX_BYTES // 2**20} MB.", "too_large")


async def read_audio(request: Request) -> bytes:
    """Read the body into memory, stopping as soon as it is too large.

    A multipart upload would be spooled to a temporary file, so the recording is
    sent as the raw request body instead.
    """
    size = request.headers.get("content-length", "")
    if size.isdigit() and int(size) > MAX_BYTES:
        raise too_large()
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > MAX_BYTES:
            raise too_large()
    return bytes(data)


def find_problem(problem_id: str) -> Problem:
    problem = PROBLEMS.get(problem_id)
    if problem is None:
        raise ServiceError(404, "Unknown problem_id.", "unknown_problem")
    return problem


def bind_input(problem: Problem, values: dict) -> dict:
    try:
        return problem.bind(values)
    except ValueError as error:
        raise ServiceError(422, str(error), "invalid_input") from error


@app.get("/health")
@app.get("/api/v1/health")
def health() -> dict[str, str | bool]:
    """Shows what is set up, without any values. It costs nothing and calls nobody."""
    settings = get_settings()
    return {
        "status": "ok",
        "sarvam_key_set": bool(settings.sarvam_api_key.get_secret_value()),
        "daily_budget_set": settings.budget_rupees is not None,
        "usage_kept_in": limits.kept_in,
    }


@app.get("/api/v1/daily", include_in_schema=False)
def daily_check(request: Request) -> dict[str, str]:
    """Called once a day by the host. Forgets old counts and keeps the database awake."""
    secret = get_settings().cron_secret.get_secret_value()
    given = request.headers.get("authorization", "")
    if not secret or not hmac.compare_digest(given.encode(), f"Bearer {secret}".encode()):
        raise ServiceError(401, "Not allowed.", "not_allowed")
    try:
        limits.tidy()
    except StoreUnavailable as error:
        raise ServiceError(503, "The usage store did not answer.", "limits_unavailable") from error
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
    visitor: str = Depends(limit_sarvam),
    transcriber: Transcriber = Depends(get_transcriber),
) -> TranscriptResponse:
    """Transcribe a recording of up to 30 seconds, sent as the request body.

    The transcript is for the student to review. It is not passed on to intent
    extraction, and the recording is not stored.
    """
    demuxer = demuxer_for(request.headers.get("content-type"))
    data = await read_audio(request)

    def work() -> TranscriptResponse:
        seconds = None
        try:
            audio = prepare_audio(data, demuxer)
            seconds = audio.duration_seconds
            # Only audio that is really sent counts.
            limits.spend(visitor, "speech", math.ceil(seconds))
            return transcriber.transcribe(audio, language)
        except ServiceError as error:
            # Enough to find out why, and nothing of what was said or who said it.
            logger.warning(
                "Recording refused: %s, %s, %d bytes, %s s", error.code, demuxer, len(data), seconds
            )
            raise

    response.headers["Cache-Control"] = "no-store"
    return await run_in_threadpool(work)


@app.post("/api/v1/intent")
def extract_intent(
    body: IntentRequest,
    visitor: str = Depends(limit_sarvam),
    extractor: IntentExtractor = Depends(get_extractor),
) -> IntentResponse:
    """Convert a typed or confirmed spoken explanation into the intended algorithm."""
    problem = find_problem(body.problem_id)
    # One explanation can take up to three calls, and each one counts.
    return extractor.extract(
        problem, body.explanation, before_call=lambda: limits.spend(visitor, "chat")
    )


@app.post("/api/v1/execute", dependencies=[Depends(limit_runs)])
def execute_code(body: ExecuteRequest) -> ExecutionResult:
    """Run C code in the restricted interpreter and return its trace.

    Mistakes in the student's code are results, so they are returned with status 200.
    """
    return execute(body.code, bind_input(find_problem(body.problem_id), body.input))


@lru_cache(maxsize=32)
def _compare(problem_id: str, logic: str, code: str, test_input: str) -> ComparisonReport:
    return compare(
        PROBLEMS[problem_id],
        IntendedAlgorithm.model_validate_json(logic),
        code,
        json.loads(test_input),
    )


def compare_once(body: CompareRequest) -> ComparisonReport:
    """The same comparison always gives the same report, so it runs once.

    The report, the likely reason and the spoken explanation all need it. The latest ones stay
    in memory only. Nobody may change the returned report.
    """
    return _compare(
        body.problem_id,
        body.intended_algorithm.model_dump_json(),
        body.code,
        json.dumps(body.input, sort_keys=True),
    )


@app.post("/api/v1/compare", dependencies=[Depends(limit_runs)])
def compare_logic(body: CompareRequest) -> ComparisonReport:
    """Compare the confirmed logic and the code with the verified solution.

    No language model is used. The same request always gives the same report.
    """
    problem = find_problem(body.problem_id)
    if body.input is not None:
        bind_input(problem, body.input)
    return compare_once(body)


@app.post("/api/v1/replay", dependencies=[Depends(limit_runs)])
def replay_input(body: ReplayRequest) -> Replay:
    """Run all three versions on one input, lined up for the visualiser.

    Like the comparison, this reveals nothing until the logic is clear and the code runs.
    """
    problem = find_problem(body.problem_id)
    bind_input(problem, body.input)
    try:
        return replay(problem, body.intended_algorithm, body.code, body.input)
    except NotReady as error:
        raise ServiceError(409, error.report.summary, "not_ready") from error


def find_mistakes(body: CompareRequest) -> ComparisonReport:
    """The report is made here, so nobody can have other text classified or spoken."""
    find_problem(body.problem_id)
    report = compare_once(body)
    if not report.findings:
        raise ServiceError(409, "There is no mistake to explain.", "no_mistake")
    return report


@app.post("/api/v1/misconceptions")
def suggest_misconceptions(
    body: MisconceptionRequest,
    visitor: str = Depends(limit_feedback),
    classifier: Classifier = Depends(get_classifier),
) -> Misconceptions:
    """Suggest which wrong idea may be behind each mistake. The verdict is already decided."""
    report = find_mistakes(body)
    limits.spend(visitor, "decision")
    return classifier.classify(
        find_problem(body.problem_id),
        body.explanation,
        body.intended_algorithm,
        body.code,
        report.findings,
    )


@app.post("/api/v1/feedback")
def speak_feedback(
    body: FeedbackRequest,
    visitor: str = Depends(limit_feedback),
    speaker: Speaker = Depends(get_speaker),
) -> Feedback:
    """Explain one mistake aloud in the student's language."""
    finding = next((f for f in find_mistakes(body).findings if f.kind == body.kind), None)
    if finding is None:
        raise ServiceError(409, "There is no such mistake to explain.", "no_mistake")
    idea = IDEAS.get(body.idea)
    code = body.code if body.kind == "implementation" else ""
    script = write_script(finding, code, idea.question if idea else None)
    return speaker.speak(script, body.language, lambda *cost: limits.spend(visitor, *cost))
