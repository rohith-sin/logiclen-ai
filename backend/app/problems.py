"""Problem catalogue.

`variables` fixes the names used in extracted expressions so that the expected,
intended and implemented logic can later be compared and executed side by side.
Reference algorithms are deliberately not kept here: this data goes into the
extraction prompt, and the model must not see the correct answer.
"""

from typing import Literal

from pydantic import BaseModel

INT_MIN, INT_MAX = -(2**31), 2**31 - 1


class InputSpec(BaseModel):
    """A value that is already declared when the student's code starts."""

    name: str
    kind: Literal["array", "int"]
    length_name: str | None = None  # the variable that holds the array's length
    max_length: int = 30


class Problem(BaseModel):
    id: str
    title: str
    statement: str
    difficulty: Literal["Easy", "Medium", "Hard"]
    topics: list[str]
    variables: dict[str, str]
    inputs: list[InputSpec]
    example: dict[str, int | list[int]]
    example_output: str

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
            if any(not INT_MIN <= item <= INT_MAX for item in items):
                raise ValueError(f"The values in {spec.name} must fit in a C int.")
            bound[spec.name] = value
            if spec.length_name:
                bound[spec.length_name] = len(items)
        return bound


PROBLEMS: dict[str, Problem] = {
    p.id: p
    for p in [
        Problem(
            id="largest-element",
            title="Largest Element in an Array",
            statement="Given an array of n integers (n >= 1), print its largest element.",
            difficulty="Easy",
            topics=["Arrays", "Loops"],
            variables={
                "a": "the input array, indexed from 0",
                "n": "the number of elements",
                "i": "the loop index",
                "max": "the variable the student uses to hold the answer so far",
            },
            inputs=[InputSpec(name="a", kind="array", length_name="n")],
            example={"a": [3, 5, 2, 9]},
            example_output="9",
        )
    ]
}
