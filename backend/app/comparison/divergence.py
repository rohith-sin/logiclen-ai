"""Finds the first point where two traces part.

Students name variables and write loops in their own way, so steps cannot be matched one
to one. Instead the traces are matched by array element: after a[k] was handled, what
would each version print?
"""

import re
from dataclasses import dataclass

from ..execution import ExecutionResult
from ..execution.trace import Step
from ..families import FAMILIES
from ..problems import INT_MIN, Shape
from .registry import engine_of
from .report import Divergence, Moment, Version

_ELEMENT = re.compile(r"(\w+)\[(\w+)\]")
_NAME = re.compile(r"[A-Za-z_]\w*")
_ENDS = re.compile(r"([A-Za-z_]\w*)\s*(<=|<|>=|>|!=)\s*([A-Za-z_]\w*)")

_NAMES = {"expected": "the expected logic", "intended": "your logic", "code": "your code"}


@dataclass
class Trace:
    version: Version
    result: ExecutionResult
    answer: str | None  # the expression that is printed, such as "max"
    array: str  # the input array
    shape: Shape = "scan"

    def __post_init__(self):
        # Where the answer is a position, a printed loop index is not an answer so far.
        self.family = FAMILIES[self.shape]
        kind = self.family.result
        if kind == "array" or (kind == "position" and self.answer in self.subscripts()):
            self.answer = None

    def subscripts(self) -> list[str]:
        """The variables used to reach into the array, such as "i" in a[i + 1]."""
        given = self.result.steps[0].variables.keys() | self.result.steps[0].arrays.keys()
        found: dict[str, None] = {}
        for step in self.result.steps:
            if step.operation != "output":
                for inside in re.findall(rf"\b{self.array}\[([^\]]+)\]", step.expression or ""):
                    found |= dict.fromkeys(n for n in _NAME.findall(inside) if n not in given)
        return list(found)

    def range_ends(self) -> tuple[str, str] | None:
        """The names of the lowest and highest index being searched, in that order."""
        for step in self.result.steps:
            if step.condition and step.loops:
                names = _ENDS.search(step.condition.expression)
                if not names or names[1] in step.arrays or names[3] in step.arrays:
                    return None
                low, high = (names[1], names[3]) if "<" in names[2] or names[2] == "!=" else (names[3], names[1])
                return None if "n" in (low, high) else (low, high)
        return None

    def looked_at(self) -> list[tuple[int, Step]]:
        """The element each round of a search read first."""
        seen, found = set(), []
        for step in self.result.steps:
            for access in step.active_indices:
                if access.array == self.array and access.access == "read" and step.loops:
                    key = step.loops[-1].line, step.loops[-1].iteration
                    if key not in seen:
                        seen.add(key)
                        found.append((access.index, step))
        return found

    def printing_loops(self) -> set[int]:
        """The lines of loops that only print, such as the one after a sort."""
        prints, works = set(), set()
        for step in self.result.steps:
            if step.loops:
                line = step.loops[0].line
                if step.operation == "output":
                    prints.add(line)
                elif any(x.array == self.array for x in step.active_indices):
                    works.add(line)
        return prints - works

    def rounds(self) -> list[Step]:
        """The last step of each round of the sorting loop."""
        printing, last = self.printing_loops(), {}
        for step in self.result.steps:
            if step.loops and step.loops[0].line not in printing:
                last[step.loops[0].line, step.loops[0].iteration] = step
        # The check that ends a loop starts a round of its own, in which nothing is read.
        read = {
            (s.loops[0].line, s.loops[0].iteration)
            for s in self.result.steps
            if s.loops and any(x.array == self.array for x in s.active_indices)
        }
        return [step for key, step in last.items() if key in read]

    def answer_at(self, step: Step) -> int | None:
        if self.answer is None:
            return None
        if self.answer in step.variables:
            return step.variables[self.answer]
        if match := _ELEMENT.fullmatch(self.answer):
            values = step.arrays.get(match[1], [])
            index = int(match[2]) if match[2].isdigit() else step.variables.get(match[2])
            if index is not None and 0 <= index < len(values):
                return values[index]
        return None

    def moment(self, step: Step) -> Moment:
        return Moment(step=step.step, line=step.line, answer=self.answer_at(step))

    def handled(self) -> dict[int, Step]:
        """For each element read, the last step of the loop round that first read it."""
        rounds: dict[tuple[int, int], Step] = {}
        for step in self.result.steps:
            if step.loops and step.operation != "error":
                rounds[step.loops[0].line, step.loops[0].iteration] = step
        handled: dict[int, Step] = {}
        for step in self.result.steps:
            for access in step.active_indices:
                if access.array == self.array and access.access == "read":
                    end = step
                    if step.loops:
                        key = step.loops[0].line, step.loops[0].iteration
                        end = rounds.get(key, step)
                    handled.setdefault(access.index, end)
        return handled

    def skipped_at(self, element: int) -> Step:
        """The step where it became clear that `element` was not going to be read."""
        steps = self.result.steps
        for step in steps:
            if any(x.array == self.array and x.index > element for x in step.active_indices):
                return step
        ended = [s for s in steps if s.loops and s.condition and not s.condition.result]
        return ended[-1] if ended else steps[-1]


def find_divergence(baseline: Trace, other: Trace, size: int) -> Divergence:
    """Compare two versions that gave different results on the same input."""

    def at(kind: str, element: int | None, left: Step, right: Step, message: str) -> Divergence:
        return Divergence(
            kind=kind,
            element=element,
            baseline=baseline.version,
            other=other.version,
            baseline_at=baseline.moment(left),
            other_at=other.moment(right),
            message=(message[0].upper() + message[1:]).replace(
                str(INT_MIN) if baseline.family.names_int_min else "\0", "INT_MIN"
            ),
        )

    us, them = _NAMES[baseline.version], _NAMES[other.version]
    last_left, last_right = baseline.result.steps[-1], other.result.steps[-1]
    # An error is the difference that matters, whatever the answers were before it.
    if error := other.result.runtime_error:
        kind = "never_ends" if other.result.status == "limit_exceeded" else "runtime_error"
        return at(kind, None, last_left, last_right, f"{them} stops with an error: {error.message}")
    if split := engine_of(baseline.shape).first_difference(baseline, other):
        return at(*split)
    by_element = baseline.family.matched_by == "element"
    left, right = (baseline.handled(), other.handled()) if by_element else ({}, {})
    # Matching by element only makes sense if both go through the array in order.
    if all(list(side) == sorted(side) for side in (left, right)):
        for k in range(size):
            if k not in left:
                continue
            name = f"{baseline.array}[{k}]"
            if k not in right:
                return at(
                    "not_checked", k, left[k], other.skipped_at(k), f"{them} does not read {name} on this input."
                )
            before, after = baseline.answer_at(left[k]), other.answer_at(right[k])
            if None not in (before, after) and before != after:
                return at(
                    "different_answer",
                    k,
                    left[k],
                    right[k],
                    f"after {name}, the answer is {before} in {us} but {after} in {them}.",
                )

    if error := baseline.result.runtime_error:
        return at(
            "output", None, last_left, last_right,
            f"{us} stops with an error, but {them} finishes. The error: {error.message}",
        )  # fmt: skip
    return at(
        "output",
        None,
        last_left,
        last_right,
        f"{us} prints {_shown(baseline.result)}, but {them} prints {_shown(other.result)}.",
    )


def different_range(baseline: Trace, other: Trace):
    """The first round in which two searches look at different elements."""
    us, them = _NAMES[baseline.version], _NAMES[other.version]
    left, right = baseline.looked_at(), other.looked_at()
    for number in range(max(len(left), len(right))):
        mine = left[number] if number < len(left) else None
        theirs = right[number] if number < len(right) else None
        if mine and theirs and mine[0] == theirs[0]:
            continue
        ends = baseline.result.steps[-1], other.result.steps[-1]
        start = f"after index {left[number - 1][0]}, " if number else ""
        if not mine:
            message = f"{start}{us} stops searching, but {them} looks at index {theirs[0]}."
        elif not theirs:
            message = f"{start}{us} looks at index {mine[0]}, but {them} stops searching."
        else:
            first = "next" if number else "first"
            message = f"{start}{us} looks at index {mine[0]} {first}, but {them} looks at index {theirs[0]}."
        return (
            "different_range", None, mine[1] if mine else ends[0],
            theirs[1] if theirs else ends[1], message,
        )  # fmt: skip
    return None


def different_array(baseline: Trace, other: Trace):
    """The first round after which two sorts have different arrays."""
    us, them = _NAMES[baseline.version], _NAMES[other.version]
    left, right, name = baseline.rounds(), other.rounds(), baseline.array
    for number, (mine, theirs) in enumerate(zip(left, right), 1):
        if mine.arrays[name] != theirs.arrays[name]:
            return (
                "different_array", None, mine, theirs,
                f"after round {number}, the array is {mine.arrays[name]} in {us} but "
                f"{theirs.arrays[name]} in {them}.",
            )  # fmt: skip
    if len(right) < len(left):
        count = f"{len(right)} round{'' if len(right) == 1 else 's'}"
        last = right[-1] if right else other.result.steps[-1]
        return (
            "different_array", None, left[len(right)], last,
            f"{them} stops after {count}, but {us} makes {len(left)}.",
        )  # fmt: skip
    return None


def _shown(result: ExecutionResult) -> str:
    return ", ".join(map(str, result.printed_values)) or "no number"
