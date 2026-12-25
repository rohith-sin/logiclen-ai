"""Says one mistake aloud in the student's language, with Sarvam Translate and Bulbul.

The English script comes from the comparison report, never from a language model. Code stays
between backticks while it is translated, so the server can check that every expression and
number came back unchanged. A translation that fails the check is not spoken.
"""

import base64
import re
from collections import Counter, OrderedDict
from collections.abc import Callable
from threading import Lock

from pydantic import BaseModel, Field
from sarvamai import SarvamAI

from .comparison.report import Finding
from .errors import ServiceError, sarvam_errors
from .schemas import SpeechLanguage

VOICES: dict[SpeechLanguage, str] = {
    "te-IN": "kavitha_te_conversation",
    "ta-IN": "gokul_ta_narration",
    "hi-IN": "ritu_hi_edtech",
    "en-IN": "simran_en_edtech",
}
SCRIPTS = {"te-IN": r"[\u0c00-\u0c7f]", "ta-IN": r"[\u0b80-\u0bff]", "hi-IN": r"[\u0900-\u097f]"}
# Both keep words such as "loop" and "index" in English, as students say them.
MODES = ("modern-colloquial", "code-mixed")
MAX_CHARACTERS = 900  # Mayura accepts 1,000
CACHED_CLIPS = 48

_CODE = re.compile(r"`([^`]*)`")
_NUMBER = re.compile(r"(?<![\w.])-?\d+")
_WORKED_OUT = re.compile(
    r"(?P<condition>`[^`]+`) is -?\d+ (?:<=|>=|==|!=|<|>) -?\d+, which is (?P<result>true|false)"
)
_HAS_ANSWER = re.compile(r"(Your logic|The expected logic) has (-?\d+) here\.")
# English words that a student might also use as a variable name.
_WORDS = {
    "a", "on", "is", "it", "so", "at", "in", "of", "to", "the", "and", "not", "no", "be",
    "input", "index", "loop", "value", "array", "element", "number", "answer", "last",
    "first", "only", "here", "true", "false", "never", "read", "check", "round", "place",
}  # fmt: skip
_SPOKEN = [
    ("&&", " and "), ("||", " or "), ("++", " plus plus "), ("--", " minus minus "),
    ("+=", " plus equals "), ("-=", " minus equals "), ("<=", " less than or equal to "),
    (">=", " greater than or equal to "), ("==", " is equal to "), ("!=", " not equal to "),
    ("<", " less than "), (">", " greater than "), ("=", " equals "), ("+", " plus "),
    ("-", " minus "), ("*", " times "), ("/", " divided by "), ("%", " mod "), ("!", " not "),
]  # fmt: skip


class Feedback(BaseModel):
    language: SpeechLanguage
    text: str = Field(description="What is said, with code between backticks.")
    english: str = Field(description="The same before translation.")
    voice: str
    media_type: str = "audio/mpeg"
    audio: str = Field(description="The speech as base64. It is synthetic.")


def write_script(finding: Finding, code: str, question: str | None) -> str:
    """The report's own cause and example, in sentences that can be spoken."""
    explanation = finding.explanation
    example = explanation.example
    if explanation.expression and explanation.expression in example:
        example = example.replace(explanation.expression, f"`{explanation.expression}`")
    example = _outside_code(example, lambda t: re.sub(r"\b[A-Za-z_]\w*\[-?\w+\]", r"`\g<0>`", t))
    names = set(re.findall(r"\b[A-Za-z_]\w*\b", f"{code} {explanation.expression or ''} max i n"))
    names = {name for name in names if name.lower() not in _WORDS}
    pattern = re.compile(rf"(?<![\w`])({'|'.join(map(re.escape, sorted(names)))})(?![\w`])")
    example = _outside_code(example, lambda t: pattern.sub(r"`\1`", t))
    cause = pattern.sub(r"`\1`", explanation.cause)
    # The numbers are on screen. Spoken, "i < n - 1 is 1 < 1" only confuses.
    example = _WORKED_OUT.sub(r"\g<condition> is \g<result>", example)
    example = _HAS_ANSWER.sub(
        lambda m: f"In {m[1][0].lower()}{m[1][1:]}, the answer at this point is {m[2]}.", example
    )
    parts = [cause, example]
    if finding.kind == "implementation" and explanation.line:
        parts.append(f"Look at line {explanation.line} again.")
    parts.append(question or "What did you want to happen there?")
    return " ".join(parts)


def _outside_code(text: str, change: Callable[[str], str]) -> str:
    pieces = re.split(r"(`[^`]*`)", text)
    return "".join(p if p.startswith("`") else change(p) for p in pieces)


def _facts(text: str) -> tuple[Counter, Counter]:
    return Counter(_CODE.findall(text)), Counter(_NUMBER.findall(_CODE.sub(" ", text)))


def keeps_facts(source: str, translated: str, language: str) -> bool:
    """Whether the code and numbers are all there, and it is in the right script."""
    return _facts(source) == _facts(translated) and bool(re.search(SCRIPTS[language], translated))


def spoken(text: str) -> str:
    """The text as Bulbul should say it: "a[i] < max" becomes "a of i less than max"."""

    def say(match: re.Match) -> str:
        words = re.sub(r"(\w+)\[([^\]]*)\]", r"\1 of \2", match[1])
        for symbol, word in _SPOKEN:
            words = words.replace(symbol, word)
        return re.sub(r"[^\w\s]|\s+", " ", words).strip()

    text = _CODE.sub(say, text)
    text = re.sub(r"\[([^\]]*)\]", r"\1", text)
    return re.sub(r" {2,}", " ", re.sub(r"(?<![\w.])-(?=\d)", "minus ", text))


class Speaker:
    def __init__(self, client: SarvamAI, translate_model: str, voice_model: str, timeout: float = 45):
        self._client = client
        self._translate_model = translate_model
        self._voice_model = voice_model
        self._options = {"timeout_in_seconds": timeout, "max_retries": 1}
        self._clips: OrderedDict[tuple[str, str], Feedback] = OrderedDict()
        self._lock = Lock()

    def speak(
        self, english: str, language: SpeechLanguage, before_call: Callable[[str, int], None]
    ) -> Feedback:
        """The same words are made only once while the server runs, to save credits."""
        if len(english) > MAX_CHARACTERS:
            raise ServiceError(422, "This explanation is too long to be spoken.", "too_long")
        key = language, english
        with self._lock:
            if clip := self._clips.get(key):
                self._clips.move_to_end(key)
                return clip
        text = english if language == "en-IN" else self._translate(english, language, before_call)
        words = spoken(text)
        before_call("voice", len(words))
        with sarvam_errors("speech"):
            result = self._client.text_to_speech.convert(
                text=words,
                language_code=language,
                model=self._voice_model,
                speaker=VOICES[language],
                output_audio_codec="mp3",
                speech_sample_rate=24000,
                temperature=0.3,  # steady, because it is an explanation
                enable_preprocessing=True,
                request_options=self._options,
            )
        audio = "".join((result.audios or [])[:1])
        if not audio or not base64.b64decode(audio):
            raise ServiceError(502, "The speech service failed. Try again.", "service_failed")
        clip = Feedback(
            language=language, text=text, english=english, voice=VOICES[language], audio=audio
        )
        with self._lock:
            self._clips[key] = clip
            while len(self._clips) > CACHED_CLIPS:
                self._clips.popitem(last=False)
        return clip

    def _translate(self, english: str, language: str, before_call: Callable[[str, int], None]) -> str:
        for mode in MODES:
            before_call("translate", len(english))
            with sarvam_errors("translation"):
                result = self._client.text.translate(
                    input=english,
                    source_language_code="en-IN",
                    target_language_code=language,
                    model=self._translate_model,
                    mode=mode,
                    numerals_format="international",
                    request_options=self._options,
                )
            text = (result.translated_text or "").strip()
            if keeps_facts(english, text, language):
                return text
        raise ServiceError(
            502,
            "The translation changed part of the explanation, so it was not used. Try English.",
            "translation_changed",
        )
