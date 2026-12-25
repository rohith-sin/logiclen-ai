"""What the comparison needs to know about a family and about a problem.

This file holds only the types and the look-ups. The entries are in `families.py` and
`known_results.py`.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..problems import Problem
    from .divergence import Trace
    from .explain import Explainer
    from .logic import Steps, Writer

Values = dict[str, int | list[int]]


@dataclass(frozen=True)
class Engine:
    """How one family of algorithms is run, tested and explained."""

    write: Callable[[Writer], None]  # its steps as C
    explainer: type[Explainer]
    inputs: Callable[[Problem], Iterator[Values]]  # simplest first, the same every time
    assumptions: Callable[[Steps], list[str]] = lambda steps: []
    # Finds where two runs part, for families whose runs cannot be matched by element.
    first_difference: Callable[[Trace, Trace], tuple | None] = lambda baseline, other: None


@dataclass(frozen=True)
class Known:
    """Wrong results that are typical for one problem.

    A pattern names a mistake only if the version printed exactly these numbers on every tested
    input. The sentence must therefore describe the result, and never guess at the reason.
    """

    patterns: list[tuple[str, Callable[[Values], list[int]]]] = field(default_factory=list)
    # Kinds of input, for "exactly those where ...".
    fails_when: list[tuple[str, Callable[[Values], bool]]] = field(default_factory=list)
    inputs: Callable[[Problem], Iterator[Values]] | None = None  # instead of the family's


ENGINES: dict[str, Engine] = {}
KNOWN: dict[str, Known] = {}


def engine_of(shape: str) -> Engine:
    return ENGINES[shape]


def known_of(problem: Problem) -> Known | None:
    return KNOWN.get(problem.id)
