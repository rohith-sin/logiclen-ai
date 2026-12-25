from enum import Enum
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    model_serializer,
)

from .languages import SpeechLanguage


def _is_text(value: str) -> str:
    """JSON can hold half of a character, which no student types and nothing can store."""
    if any("\ud800" <= char <= "\udfff" for char in value):
        raise ValueError("this text has a character that cannot be read")
    return value


Text = Annotated[str, AfterValidator(_is_text)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StepStatus(str, Enum):
    stated = "stated"
    implied = "implied"
    missing = "missing"


StepName = Literal[
    "initialisation",
    "loop_start",
    "loop_end_condition",
    "comparison",
    "update",
    "output",
    # Linear search
    "after_match",
    "not_found",
    # Second-largest distinct element
    "second_start",
    "second_comparison",
    "second_update",
    # Binary search
    "low_start",
    "high_start",
    "middle",
    "direction",
    "direction_true",
    "direction_false",
    # Bubble sort
    "outer_start",
    "outer_condition",
    "inner_start",
    "inner_condition",
    "early_stop",
]
# The steps of the first problem. The others are listed with each problem in problems.py.
STEP_NAMES: tuple[StepName, ...] = StepName.__args__[:6]


class Step(Strict):
    # Field order matters: the model quotes the student before writing code,
    # which keeps the expression tied to what was actually said.
    evidence: Text | None = Field(
        description="Exact words copied from the explanation; null when missing."
    )
    status: StepStatus = Field(
        description="stated: said directly. implied: determined by the student's words. "
        "missing: not said, or too vague to write as an expression."
    )
    expression: Text | None = Field(
        description="Literal C-style translation of the evidence; null when missing."
    )


class AlternativeReading(Strict):
    step: StepName
    readings: list[str] = Field(
        description="Two or more different C-style expressions the words could mean."
    )


class ElementsVisited(str, Enum):
    every_element = "every_element"
    all_except_first = "all_except_first"
    explicit_indexes = "explicit_indexes"
    not_mentioned = "not_mentioned"


class Traversal(Strict):
    evidence: str | None = Field(
        description="Exact words saying which elements are visited; null if none."
    )
    elements: ElementsVisited = Field(
        description="every_element: all, every or each element, with none left out. "
        "all_except_first: only when the quoted words mean remaining, rest or other. "
        "explicit_indexes: only when index numbers or bounds are given. "
        "Visiting them one by one changes nothing."
    )


class ModelOutput(Strict):
    """The JSON contract given to the model."""

    traversal: Traversal
    condition_words: str | None = Field(
        description="Exact word or symbol from the explanation meaning greater, smaller, "
        "equal or similar. Words that only mean compare or check do not count: use null."
    )
    loop_end_words: str | None = Field(
        description="Exact words or symbols from the explanation saying where the loop "
        "stops, such as a bound or the end of the array. null if only a start is given."
    )
    initialisation: Step
    loop_start: Step
    loop_end_condition: Step
    comparison: Step
    update: Step
    output: Step
    alternative_readings: list[AlternativeReading]


class Ambiguity(BaseModel):
    step: StepName
    reason: Literal["not_specified", "multiple_readings", "unverified_quote", "cannot_run"]
    question: str
    readings: list[str] = []


class IntendedAlgorithm(BaseModel):
    """The confirmed logic. Only the steps of its own problem are set."""

    model_config = ConfigDict(extra="forbid")

    initialisation: Step | None = None
    second_start: Step | None = None
    low_start: Step | None = None
    high_start: Step | None = None
    outer_start: Step | None = None
    outer_condition: Step | None = None
    inner_start: Step | None = None
    inner_condition: Step | None = None
    loop_start: Step | None = None
    loop_end_condition: Step | None = None
    middle: Step | None = None
    comparison: Step | None = None
    update: Step | None = None
    after_match: Step | None = None
    second_comparison: Step | None = None
    second_update: Step | None = None
    direction: Step | None = None
    direction_true: Step | None = None
    direction_false: Step | None = None
    early_stop: Step | None = None
    output: Step | None = None
    not_found: Step | None = None
    ambiguities: list[Ambiguity]

    @model_serializer(mode="wrap")
    def _only_own_steps(self, handler):
        return {name: value for name, value in handler(self).items() if value is not None}


class IntentRequest(Strict):
    problem_id: str = "largest-element"
    explanation: Text = Field(min_length=3, max_length=2000)


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int


class IntentResponse(BaseModel):
    problem_id: str
    explanation: str
    intended_algorithm: IntendedAlgorithm
    needs_clarification: bool
    model: str
    usage: Usage | None = None


class ExecuteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    problem_id: str = "largest-element"
    code: Text = Field(
        max_length=5000,
        description="Statements only, or a whole program with main. The input variables "
        "are already declared.",
    )
    input: dict[str, StrictInt | list[StrictInt]] = Field(
        description="The test input by variable name. Array lengths are filled in.",
        examples=[{"a": [3, 5, 2, 9]}],
    )


class CompareRequest(ExecuteRequest):
    intended_algorithm: IntendedAlgorithm
    confirmed: Literal[True] = Field(
        description="The student has reviewed the intended logic and agrees with it."
    )
    input: dict[str, StrictInt | list[StrictInt]] | None = Field(
        default=None,
        description="An input to try first. Without it, the simplest input that shows a "
        "mistake is used.",
    )


class ReplayRequest(CompareRequest):
    input: dict[str, StrictInt | list[StrictInt]] = Field(description="The input to replay.")


class MisconceptionRequest(CompareRequest):
    explanation: Text = Field(min_length=3, max_length=2000)


class FeedbackRequest(CompareRequest):
    kind: Literal["conceptual", "implementation"] = Field(
        description="Which mistake of the report to explain."
    )
    language: SpeechLanguage
    idea: str | None = Field(
        default=None, max_length=40, description="An idea from /misconceptions, to ask about."
    )


class TranscriptResponse(BaseModel):
    transcript: str = Field(
        description="Exactly what speech recognition returned. The student must review it "
        "before it is sent to /api/v1/intent."
    )
    language_code: str = Field(description="The main language detected in the speech.")
    language_probability: float
    warnings: list[Literal["language_mismatch", "check_carefully"]]
    duration_seconds: float
    model: str
    request_id: str | None = None
