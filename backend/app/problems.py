"""Problem catalogue.

`variables` fixes the names used in extracted expressions so that the expected,
intended and implemented logic can later be compared and executed side by side.
Reference algorithms are deliberately not kept here: this data goes into the
extraction prompt, and the model must not see the correct answer.
"""

from pydantic import BaseModel


class Problem(BaseModel):
    id: str
    title: str
    statement: str
    variables: dict[str, str]


PROBLEMS: dict[str, Problem] = {
    p.id: p
    for p in [
        Problem(
            id="largest-element",
            title="Largest Element in an Array",
            statement="Given an array of n integers (n >= 1), print its largest element.",
            variables={
                "a": "the input array, indexed from 0",
                "n": "the number of elements",
                "i": "the loop index",
                "max": "the variable the student uses to hold the answer so far",
            },
        )
    ]
}
