from typing import Literal

from pydantic import BaseModel, Field

from ..execution import CodeProblem, ExecutionResult
from ..schemas import Ambiguity, StepName

Verdict = Literal[
    "correct",
    "conceptual",
    "implementation",
    "both",
    "explanation_differs",
    "unclear_explanation",
    "code_cannot_run",
]
Version = Literal["expected", "intended", "code"]


class Moment(BaseModel):
    """A place in one version's trace."""

    step: int
    line: int | None
    answer: int | None = Field(description="The value that would be printed at this point.")


class Divergence(BaseModel):
    """The first point where two versions part on the same input."""

    kind: Literal[
        "not_checked",
        "different_answer",
        "different_range",
        "different_array",
        "runtime_error",
        "never_ends",
        "output",
    ]
    element: int | None = Field(description="The array index being handled, if there is one.")
    baseline: Version
    other: Version
    baseline_at: Moment
    other_at: Moment
    message: str


Area = Literal["loop", "start", "comparison", "update", "output", "other"]


class Explanation(BaseModel):
    """Why two versions part, from recorded runs only."""

    cause: str = Field(description="The general cause. Checked on arrays of several lengths.")
    example: str = Field(description="What happened on this input, with the values.")
    scope: str = Field(description="On how many of the tested inputs it happened.")
    line: int | None = Field(description="The line of the version that is wrong.")
    expression: str | None = Field(description="The part of that line that decided it.")
    area: Area = Field(
        description="The part of an algorithm that is wrong, so that mistakes can be counted."
    )


class Tally(BaseModel):
    """How often one version gave the expected result."""

    passed: int
    tested: int


class Finding(BaseModel):
    """One mistake, shown on the simplest input found that exposes it."""

    kind: Literal["conceptual", "implementation"]
    input: dict[str, int | list[int]]
    expected_output: str
    intended_output: str
    code_output: str
    divergence: Divergence
    explanation: Explanation
    steps_to_review: list[StepName] = Field(
        description="Conceptual mistakes only: the fewest steps of the intended logic that "
        "must change for it to work. Empty if more than two must."
    )


class VersionRun(BaseModel):
    source: str = Field(description="The C code that produced the trace.")
    result: ExecutionResult


class Runs(BaseModel):
    """All three versions on one input, for the synchronised panels."""

    input: dict[str, int | list[int]]
    expected: VersionRun
    intended: VersionRun
    code: VersionRun


Event = Literal[
    "start", "check", "compare", "update", "advance", "output", "other", "error"
]


class Frame(BaseModel):
    """One moment of the shared timeline."""

    event: Event
    element: int | None = Field(description="The array index being handled, if there is one.")
    round: int | None = Field(
        description="The loop round, when the versions read the array in different orders."
    )
    moved: list[Version] = Field(description="The versions that took a step. The others wait.")
    steps: dict[Version, int] = Field(description="Where each version is in its own trace.")
    answers: dict[Version, int | None] = Field(description="What each would print now.")


class Split(BaseModel):
    """A mistake that shows on the replayed input."""

    kind: Literal["conceptual", "implementation"]
    frame: int = Field(description="The frame where it can first be seen.")
    divergence: Divergence
    cause: str
    example: str
    line: int | None = Field(description="The line of the version that is wrong.")
    expression: str | None


class ReplayRun(VersionRun):
    answer: str | None = Field(description='The expression that is printed, such as "max".')
    index: str | None = Field(description='The loop variable, such as "i".')
    pointers: list[str] = Field(description='Variables that point into the array, such as "mid".')
    range: list[str] = Field(description='Binary search only: the ends of the range, if known.')


class Replay(BaseModel):
    """All three versions on one input, lined up for playback."""

    input: dict[str, int | list[int]]
    runs: dict[Version, ReplayRun]
    frames: list[Frame]
    splits: list[Split] = Field(description="Empty if all results are the same on this input.")


class ComparisonReport(BaseModel):
    problem_id: str
    verdict: Verdict
    summary: str
    findings: list[Finding] = []
    runs: Runs | None = None
    assumptions: list[str] = []
    inputs_tested: int = 0
    intended_tally: Tally | None = None
    code_tally: Tally | None = None
    questions: list[Ambiguity] = Field(
        default=[], description="What the student must make clear before a comparison."
    )
    code_errors: list[CodeProblem] = []
