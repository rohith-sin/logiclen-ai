"""What a problem consists of.

`steps` lists what a student has to explain, with the question asked when a step is missing.
`variables` fixes the names used in extracted expressions so that the expected, intended and
implemented logic can later be compared and executed side by side.

Reference algorithms are deliberately not kept here: this data goes into the extraction
prompt and to the browser, and neither may contain the answer.
"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from ..families import FAMILIES

INT_MIN, INT_MAX = -(2**31), 2**31 - 1

# The name of a family in families.py.
Shape = str


class InputSpec(BaseModel):
    """A value that is already declared when the student's code starts."""

    name: str
    kind: Literal["array", "int"]
    length_name: str | None = None  # the variable that holds the array's length
    max_length: int = 30
    smallest: int = INT_MIN
    largest: int = INT_MAX
    increasing: bool = False  # sorted, and no value twice


class StepSpec(BaseModel):
    """One thing the student has to explain."""

    name: str
    label: str
    question: str = Field(description="Asked when the step is missing. Never hints at the answer.")
    kind: Literal["assign", "condition", "action", "choice"] = Field(exclude=True)
    note: str = Field(exclude=True, description="What the extraction model is told.")
    optional: bool = False
    about: str | None = Field(
        default=None, exclude=True, description="The variable that a starting step is about."
    )


class Example(BaseModel):
    input: dict[str, int | list[int]]
    output: str
    note: str | None = None


class Problem(BaseModel):
    id: str
    title: str
    statement: str
    constraints: list[str]
    concept: str = Field(description="The part of the library that lists this problem.")
    difficulty: Literal["Easy", "Medium", "Hard"]
    practises: list[Literal["loop", "start", "comparison", "update", "output"]] = Field(
        description="The kinds of mistake that are easy to make here, for recommendations."
    )
    topics: list[str]
    shape: Shape
    variables: dict[str, str]
    steps: list[StepSpec]
    inputs: list[InputSpec]
    example: dict[str, int | list[int]]
    example_output: str
    more_examples: list[Example] = []
    ideas: tuple[str, ...] | None = Field(
        default=None,
        exclude=True,
        description="The wrong ideas Prism may choose from. Without it, those of the family.",
    )
    reader: Literal["shared", "first"] = Field(
        default="shared",
        exclude=True,
        description='"first" is the prompt in intent.py, written for the first problem only.',
    )

    @field_validator("shape")
    @classmethod
    def _known(cls, shape: str) -> str:
        if shape not in FAMILIES:
            raise ValueError(f"There is no family named {shape}.")
        return shape

    @property
    def family(self):
        return FAMILIES[self.shape]

    @property
    def step_names(self) -> tuple[str, ...]:
        return tuple(step.name for step in self.steps)

    @property
    def array(self) -> str:
        """The name of the input array, or nothing for a problem about plain numbers."""
        return next((spec.name for spec in self.inputs if spec.kind == "array"), "")

    def step(self, name: str) -> StepSpec:
        return next(spec for spec in self.steps if spec.name == name)

    def question(self, step: str) -> str:
        return self.step(step).question

    def bind(self, values: dict[str, int | list[int]]) -> dict[str, int | list[int]]:
        """Check a test input and return every variable the code starts with."""
        names = [spec.name for spec in self.inputs]
        if set(values) != set(names):
            raise ValueError(f"The input must have exactly these values: {', '.join(names)}.")
        bound: dict[str, int | list[int]] = {}
        for spec in self.inputs:
            value = values[spec.name]
            if isinstance(value, list) != (spec.kind == "array"):
                kind = "a list of integers" if spec.kind == "array" else "an integer"
                raise ValueError(f"{spec.name} must be {kind}.")
            items = value if isinstance(value, list) else [value]
            if not 1 <= len(items) <= spec.max_length:
                raise ValueError(f"{spec.name} must have 1 to {spec.max_length} elements.")
            if any(not spec.smallest <= item <= spec.largest for item in items):
                if (spec.smallest, spec.largest) == (INT_MIN, INT_MAX):
                    raise ValueError(f"The values in {spec.name} must fit in a C int.")
                raise ValueError(
                    f"The values in {spec.name} must be from {spec.smallest} to {spec.largest}."
                )
            if spec.increasing and any(x >= y for x, y in zip(items, items[1:])):
                raise ValueError(f"{spec.name} must be sorted, with no value twice.")
            bound[spec.name] = value
            if spec.length_name:
                bound[spec.length_name] = len(items)
        return bound
