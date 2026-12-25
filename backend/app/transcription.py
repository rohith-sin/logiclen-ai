"""Turns a student's spoken explanation into text with Sarvam Saaras."""

from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from .audio import PreparedAudio
from .errors import ServiceError, sarvam_errors
from .schemas import TranscriptResponse

# Programming words that Saaras otherwise mishears ("max" became "marks" in Tamil).
# Never add comparison words such as "greater" here: key terms bias recognition,
# and must not push a student's logic towards the right answer.
KEYTERMS = [
    "array", "element", "index", "loop", "variable",
    "maximum", "minimum", "max", "min",
    # Every index the problems use. With only "a of i" here, "a of mid" was heard as "a of i".
    "a of i", "a of j", "a of mid",
]

# With key terms, Saaras can invent text for audio without speech. In testing such
# text had a language probability near 0.12, against 0.98 or more for real speech.
MIN_LANGUAGE_PROBABILITY = 0.5
CONFIDENT_LANGUAGE_PROBABILITY = 0.8


class Transcriber:
    def __init__(self, client: SarvamAI, model: str, timeout: float = 45):
        self._client = client
        self._model = model
        self._timeout = timeout

    def transcribe(
        self, audio: PreparedAudio, expected_language: str | None = None
    ) -> TranscriptResponse:
        with sarvam_errors("speech"):
            try:
                result = self._client.speech_to_text.transcribe(
                    file=("recording.wav", audio.wav, "audio/wav"),
                    model=self._model,
                    # English terms stay in English, the rest in its own script.
                    mode="codemix",
                    # Detection is always on: a fixed language makes Saaras return
                    # words even for noise, and gives no probability to check.
                    language_code="unknown",
                    keyterms=KEYTERMS,
                    request_options={
                        "timeout_in_seconds": self._timeout,
                        "max_retries": 2,
                    },
                )
            except ApiError as error:
                if error.status_code in (400, 422):
                    raise ServiceError(
                        422,
                        "The recording could not be read. Record it again.",
                        "invalid_audio",
                    ) from error
                raise

        transcript = (result.transcript or "").strip()
        probability = result.language_probability or 0.0
        if not transcript or not result.language_code:
            raise ServiceError(422, "No speech was heard. Try again.", "no_speech")
        if probability < MIN_LANGUAGE_PROBABILITY:
            raise ServiceError(
                422,
                "The speech was not clear enough. Try again in a quieter place.",
                "unclear_speech",
            )

        warnings = []
        if expected_language and result.language_code != expected_language:
            warnings.append("language_mismatch")
        if probability < CONFIDENT_LANGUAGE_PROBABILITY:
            warnings.append("check_carefully")
        return TranscriptResponse(
            transcript=transcript,
            language_code=result.language_code,
            language_probability=probability,
            warnings=warnings,
            duration_seconds=audio.duration_seconds,
            model=self._model,
            request_id=result.request_id,
        )
