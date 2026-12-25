"""The problem catalogue: one file for each concept, holding only data.

Reference answers are deliberately not kept here. This data goes into the extraction prompt and
to the browser, and neither may contain the answer. See CONTRIBUTING.md for how to add a problem.
"""

from . import best_value, searching, sorting, totals
from .model import (
    INT_MAX,
    INT_MIN,
    Example,
    InputSpec,
    Problem,
    Shape,
    StepSpec,
)

# The order of the original five is kept, because the first one opens as the example.
_FIRST = ("largest-element", "linear-search", "second-largest", "binary-search", "bubble-sort")
_ALL = {p.id: p for group in (best_value, totals, searching, sorting) for p in group.PROBLEMS}

PROBLEMS: dict[str, Problem] = {name: _ALL[name] for name in _FIRST} | _ALL

__all__ = [
    "INT_MAX",
    "INT_MIN",
    "PROBLEMS",
    "Example",
    "InputSpec",
    "Problem",
    "Shape",
    "StepSpec",
]
