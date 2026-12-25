"""Finds the first point where two traces part.

Students name variables and write loops in their own way, so steps cannot be matched one
to one. Instead the traces are matched by array element: after a[k] was handled, what
would each version print?
"""

import re
from dataclasses import dataclass

from ..execution import ExecutionResult
from ..execution.trace import Step
from .report import Divergence, Moment, Version

_ELEMENT = re.compile(r"(\w+)\[(\w+)\]")

_NAMES = {"expected": "the expected logic", "intended": "your logic", "code": "your code"}


@dataclass
class Trace:
    version: Version
    result: ExecutionResult
    answer: str | None  # the expression that is printed, such as "max"
    array: str  # the input array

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
            message=message[0].upper() + message[1:],
        )

    us, them = _NAMES[baseline.version], _NAMES[other.version]
    left, right = baseline.handled(), other.handled()
    # Matching by element only makes sense if both go through the array in order.
    if all(list(side) == sorted(side) for side in (left, right)):
        for k in range(size):
            if k not in left:
                continue
            name = f"{baseline.array}[{k}]"
            if k not in right:
                if other.result.runtime_error:
                    break  # it stopped before reaching this element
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

    last_left, last_right = baseline.result.steps[-1], other.result.steps[-1]
    if error := other.result.runtime_error:
        kind = "never_ends" if other.result.status == "limit_exceeded" else "runtime_error"
        return at(kind, None, last_left, last_right, f"{them} stops with an error: {error.message}")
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


def _shown(result: ExecutionResult) -> str:
    return ", ".join(map(str, result.printed_values)) or "no number"
