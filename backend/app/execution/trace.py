"""The execution trace, designed for playback.

Each step holds the full state after it ran, so a player can jump to any step or play
backwards without recalculating anything. `changes` holds the values before and after,
so a player can animate a step in either direction.

The snapshots are the truth. Variables appear and disappear as blocks start and end,
and that is not a step of its own, so do not rebuild the state from `changes` alone.
"""

from typing import Literal

from pydantic import BaseModel, Field

Operation = Literal[
    "start",
    "declare",
    "assign",
    "evaluate",  # an expression that changes nothing, such as "max == a[i];"
    "condition",
    "output",
    "break",
    "continue",
    "return",
    "error",
]
Status = Literal["completed", "code_error", "runtime_error", "limit_exceeded"]


class CodeProblem(BaseModel):
    code: str
    message: str
    line: int | None = None
    column: int | None = None


class Change(BaseModel):
    name: str
    index: int | None = Field(description="The array index, or null for a plain variable.")
    before: int | None = Field(description="null means the value was not set.")
    after: int | None


class ArrayAccess(BaseModel):
    array: str
    index: int
    access: Literal["read", "write", "invalid"] = Field(
        description="\"invalid\" means the index is outside the array."
    )
    value: int | None


class Comparison(BaseModel):
    expression: str
    left: int
    operator: str
    right: int
    result: bool


class Condition(BaseModel):
    expression: str
    result: bool
    comparisons: list[Comparison] = Field(
        description="The comparisons that were made, in order. One skipped by && or || is absent."
    )


class LoopState(BaseModel):
    line: int
    kind: Literal["for", "while"]
    iteration: int = Field(description="Starts at 1. The check that ends a loop has the next number.")


class Step(BaseModel):
    step: int
    line: int | None
    operation: Operation
    expression: str | None = Field(description="The code that ran, with spacing normalised.")
    variables: dict[str, int | None] = Field(
        description="Visible variables after this step. null means declared but not set."
    )
    arrays: dict[str, list[int | None]]
    changes: list[Change]
    active_indices: list[ArrayAccess]
    condition: Condition | None = None
    loops: list[LoopState] = Field(description="Loops now running, outermost first.")
    output: str | None = Field(default=None, description="Text printed by this step.")
    output_length: int = Field(description="Length of the program's output after this step.")
    error: CodeProblem | None = None


class ExecutionResult(BaseModel):
    status: Status
    output: str
    printed_values: list[int] = Field(
        description="The numbers printed with %d or %i, or as text such as \"-1\", in order."
    )
    return_value: int | None = None
    steps: list[Step]
    code_errors: list[CodeProblem] = Field(
        description="Syntax errors and unsupported code. If there are any, nothing was run."
    )
    runtime_error: CodeProblem | None = None
