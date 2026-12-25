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

    kind: Literal["not_checked", "different_answer", "runtime_error", "never_ends", "output"]
    element: int | None = Field(description="The array index being handled, if there is one.")
    baseline: Version
    other: Version
    baseline_at: Moment
    other_at: Moment
    message: str


class Explanation(BaseModel):
    """Why two versions part, from recorded runs only."""

    cause: str = Field(description="The general cause. Checked on arrays of several lengths.")
    example: str = Field(description="What happened on this input, with the values.")
    scope: str = Field(description="On how many of the tested inputs it happened.")
    line: int | None = Field(description="The line of the version that is wrong.")
    expression: str | None = Field(description="The part of that line that decided it.")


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
