"""Says why two versions differ, using only what the interpreter recorded.

A general cause, such as "your loop stops before the final element", is stated only if runs
on several other arrays show the same thing. Otherwise only this input is described.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from ..execution.trace import Condition, Step
from .divergence import Trace
from .registry import Known
from .report import Area, Divergence, Explanation

SUBJECT = {"expected": "The expected logic", "intended": "Your logic", "code": "Your code"}
OWNER = {"expected": "the expected logic's", "intended": "your logic's", "code": "your code's"}
MIN_CASES = 3  # inputs needed before a pattern is mentioned

Array = list[int]
Behaviour = tuple


@dataclass
class Outcome:
    """What the two versions did on one tested input."""

    values: dict
    right: Behaviour  # the expected logic
    baseline: Behaviour
    other: Behaviour

    @property
    def array(self) -> Array:
        return self.values["a"]


# What a version printed, if it was the same kind of value on every tested input.
PRINTED: list[tuple[str, Callable[[Array, Behaviour], int]]] = [
    ("the smallest element", lambda a, right: min(a)),
    ("the first element", lambda a, right: a[0]),
    ("the last element", lambda a, right: a[-1]),
    ("the position of the largest element", lambda a, right: a.index(max(a))),
]
# When a version fails, if that is on exactly these inputs.
FAILS_WHEN: list[tuple[str, Callable[[Array], bool]]] = [
    ("every element is negative", lambda a: max(a) < 0),
    ("the last element is larger than all the others", lambda a: len(a) > 1 and a[-1] > max(a[:-1])),
    ("the first element is larger than all the others", lambda a: len(a) > 1 and a[0] > max(a[1:])),
    ("the array has one element", lambda a: len(a) == 1),
]


def _text(values: dict) -> str:
    """Such as "[3, 1] with target 3", or "n = 5" for a problem about plain numbers."""
    arrays = [f"[{', '.join(map(str, v))}]" for v in values.values() if isinstance(v, list)]
    numbers = {name: v for name, v in values.items() if not isinstance(v, list)}
    if not arrays:
        return ", ".join(f"{name} = {v}" for name, v in numbers.items())
    return " with ".join([*arrays, *(f"{name} {v}" for name, v in numbers.items())])


def _values(condition: Condition) -> str:
    """Such as "i < n - 1 is 1 < 1, which is false"."""
    verdict = "true" if condition.result else "false"
    if len(condition.comparisons) == 1:
        c = condition.comparisons[0]
        return f"{condition.expression} is {c.left} {c.operator} {c.right}, which is {verdict}"
    return f"{condition.expression} is {verdict}"


def loop_checks(trace: Trace) -> list[Step]:
    """The checks that decide whether a loop runs again: the first step of each round."""
    seen: set[tuple[int, int]] = set()
    checks = []
    for step in trace.result.steps:
        if step.loops:
            key = step.loops[-1].line, step.loops[-1].iteration
            if key not in seen:
                seen.add(key)
                if step.condition:
                    checks.append(step)
    return checks


def _round(trace: Trace, last: Step) -> list[Step]:
    """The steps of the loop round that ended with `last`."""
    if not last.loops:
        return [last]
    line, number = last.loops[0].line, last.loops[0].iteration
    return [
        s
        for s in trace.result.steps
        if s.loops and (s.loops[0].line, s.loops[0].iteration) == (line, number)
    ]


def _setter(trace: Trace, last: Step | None = None) -> Step | None:
    """The step that last changed the answer."""
    steps = trace.result.steps[: last.step + 1] if last else trace.result.steps
    return next(
        (s for s in reversed(steps) if any(c.name == trace.answer for c in s.changes)), None
    )


def _first_setter(trace: Trace) -> Step | None:
    """The step that first gave the answer a value."""
    steps = trace.result.steps
    return next((s for s in steps if any(c.name == trace.answer for c in s.changes)), None)


class Explainer:
    """For one loop over one array. Other kinds of algorithm build on it in causes.py."""

    fails_when = [
        (text, lambda v, holds=holds: "a" in v and holds(v["a"])) for text, holds in FAILS_WHEN
    ]
    # Results that name a mistake when they came out on every tested input.
    patterns: list[tuple[str, Callable[[dict], list[int]]]] = []

    def __init__(
        self,
        baseline: Trace,
        other: Trace,
        split: Divergence,
        values: dict,
        outcomes: list[Outcome],
        probe: Callable[[dict], tuple[Trace, Trace]],
        known: Known | None = None,
    ):
        self.known = known
        if known:
            self.patterns, self.fails_when = known.patterns, known.fails_when
        self.baseline, self.other, self.split = baseline, other, split
        self.values, self.array = values, values.get(baseline.array, [])
        self.outcomes, self._probe = outcomes, probe
        self.us, self.them = baseline.version, other.version
        self.us_text = SUBJECT[self.us][0].lower() + SUBJECT[self.us][1:]
        self.Them, self.on = SUBJECT[other.version], f"On input {_text(values)}"

    def probe(self, array: Array) -> tuple[Trace, Trace]:
        """Runs both on another array. A target is then never in it, so nothing stops early."""
        target = {"target": max(array) + 1} if "target" in self.values else {}
        return self._probe({"a": array, **target})

    def find_cause(self):
        """The cause, the example and the step to point at, or None if nothing is certain."""
        parts = self._printing()
        if not parts and self.split.kind == "not_checked":
            parts = self._skipped()
        if not parts and self.split.kind == "different_answer":
            parts = self._answer()
        return parts or self._start() or self._known_result()

    def _known_result(self):
        """A typical wrong result whose cause was not found in the steps."""
        if not self.known or not (text := self.pattern()):
            return None
        prints = [s for s in self.other.result.steps if s.operation == "output"]
        shown = ", ".join(map(str, self.other.result.printed_values)) or "no number"
        right = ", ".join(map(str, self.baseline.result.printed_values)) or "no number"
        return (
            f"{self.Them} {text}.",
            f"{self.on}, it prints {shown}. {SUBJECT[self.us]} prints {right}.",
            prints[-1] if prints else None,
        )

    def explain(self) -> Explanation:
        parts = self._error() if self.other.result.runtime_error else self.find_cause()
        cause, example, step = parts or (None, None, None)
        return Explanation(
            cause=cause or f"{self.Them} does not give the same result as {self.us_text}.",
            example=example or f"{self.on}: {self.split.message}",
            scope=self._scope(),
            line=step.line if step else None,
            expression=step.expression if step else None,
            area=self._area(step),
        )

    def _area(self, step: Step | None) -> Area:
        """Which part of the algorithm the blamed step belongs to."""
        trace = self.other
        error = trace.result.runtime_error
        if error and error.code in ("index_out_of_bounds", "step_limit"):
            return "loop"
        if error and error.code == "uninitialised_variable" and self.known:
            return "start"
        if not step:
            names = {"not_checked": "loop", "output": "output"}
            return names.get(self.split.kind, "other")
        checks = loop_checks(trace)
        if step.operation in ("break", "continue") or step.step in {s.step for s in checks}:
            return "loop"
        if step.operation == "output":
            return "output"
        if step.condition:
            return "comparison"
        if not step.changes:
            return "other"
        ends = set(trace.range_ends() or ())
        if checks and checks[0].condition:
            ends |= set(re.findall(r"[A-Za-z_]\w*", checks[0].condition.expression)[:1])
        in_loop_line = step.line in {s.line for s in checks}
        if step.changes[0].name in ends and (in_loop_line or not step.loops):
            return "loop"
        return "update" if step.loops else "start"

    def _scope(self) -> str:
        """On which of the tested inputs the results differed."""
        failed = sum(o.other != o.baseline for o in self.outcomes)
        total = len(self.outcomes)
        count = "all" if failed == total else f"{failed} of the"
        count = f"{self.Them} and {self.us_text} differed on {count} {total} tested inputs"
        for text, holds in self.fails_when:
            if failed >= MIN_CASES and all(
                holds(o.values) == (o.other != o.baseline) for o in self.outcomes
            ):
                return f"{count}: exactly those where {text}."
        return f"{count}."

    # Errors

    def _error(self):
        result = self.other.result
        error, steps = result.runtime_error, result.steps
        checks = loop_checks(self.other)
        last_check = checks[-1] if checks else None
        if result.status == "limit_exceeded":
            if last_check and steps[-1].loops and last_check.condition.result:
                rounds = last_check.loops[-1].iteration
                return (
                    f"{self.Them} has a loop that did not end.",
                    f"{self.on}, {last_check.condition.expression} was still true in round "
                    f"{rounds}, so the run was stopped.",
                    last_check,
                )
            return f"{self.Them} did not finish.", f"{self.on}: {error.message}", steps[-1]
        if error.code == "uninitialised_variable" and self.known:
            name = error.message.split(" is used")[0]
            return (
                f"{self.Them} uses {name} before giving it a value.",
                f"{self.on}: {error.message}",
                steps[-1],
            )
        failing = next(
            (s for s in reversed(steps) if any(x.access == "invalid" for x in s.active_indices)),
            None,
        )
        if not failing:
            return f"{self.Them} stops with an error.", f"{self.on}: {error.message}", steps[-1]
        bad = next(x for x in failing.active_indices if x.access == "invalid")
        size = len(self.array)
        where = "past the end" if bad.index >= size else "before the start"
        cause = f"{self.Them} reads {where} of the array."
        limits = "The only index is 0." if size == 1 else f"The last index is {size - 1}."
        compared = last_check.condition.comparisons if last_check else []
        if last_check and last_check.condition.result and any(
            bad.index in (c.left, c.right) for c in compared
        ):  # the loop let this index in
            return (
                cause,
                f"{self.on}, {_values(last_check.condition)}, so the loop goes on and reads "
                f"index {bad.index}. {limits}",
                last_check,
            )
        return cause, f"{self.on}, it reads index {bad.index}. {limits}", failing

    # Wrong number of printed values

    def _printing(self):
        mine, theirs = (t.result.printed_values for t in (self.baseline, self.other))
        if len(mine) == len(theirs):
            return None
        if not theirs:
            longer = self.probe([1, 2, 3])[1].result.steps
            if inside := next((s for s in longer if s.operation == "output" and s.loops), None):
                return (
                    f"{self.Them} prints inside the loop.",
                    f"{self.on}, that line is never reached, so no number is printed.",
                    inside,
                )
            always = all(len(o.other) == 1 for o in self.outcomes)
            cause = "never prints an answer" if always else "does not always print an answer"
            return f"{self.Them} {cause}.", f"{self.on}, no number is printed.", None
        prints = [s for s in self.other.result.steps if s.operation == "output"]
        inside = next((s for s in prints if s.loops), None)
        numbers = "1 number" if len(theirs) == 1 else f"{len(theirs)} numbers"
        cause = "prints inside the loop" if inside else "prints a different number of values"
        return (
            f"{self.Them} {cause}.",
            f"{self.on}, it prints {numbers} instead of {len(mine)}: {', '.join(map(str, theirs))}.",
            inside or prints[-1],
        )

    # Elements that were never read

    def _skipped(self):
        k, steps = self.split.element, self.other.result.steps
        checks = loop_checks(self.other)
        stop = next((s for s in reversed(checks) if not s.condition.result), None)
        left_early = next((s for s in steps if s.operation in ("break", "return") and s.loops), None)
        if not checks:
            return (
                f"{self.Them} has no loop that goes through the array.",
                f"{self.on}, index {k} is never read.",
                None,
            )
        if left_early and k > max(self.other.handled(), default=-1):
            return (
                f"{self.Them} leaves the loop before every element is read.",
                f"{self.on}, {left_early.operation} ends the loop, so index {k} is skipped.",
                left_early,
            )
        cause = self._skipped_everywhere()
        given = steps[0].variables.keys() | steps[0].arrays.keys()
        names = re.findall(r"[A-Za-z_]\w*", checks[0].condition.expression)
        index = next((n for n in names if n not in given), None)  # such as "i"

        def value(step: Step) -> int | None:
            return step.variables.get(index)

        def sets_index(step: Step) -> bool:
            return any(c.name == index for c in step.changes)

        if stop and value(stop) == k:
            return (
                cause or f"{self.Them} stops its loop too early on this input.",
                f"{self.on}, index {k} is skipped because {_values(stop.condition)}.",
                stop,
            )
        start = next((s for s in reversed(steps[: checks[0].step]) if sets_index(s)), None)
        up = [s for s in steps if s.step > checks[0].step and sets_index(s)]
        if start and value(start) is not None and value(start) > k and (
            not up or value(up[0]) > value(start)
        ):
            first = _first_setter(self.other)
            holds = ""
            if k == 0 and first and not first.loops:
                holds = f" {self.other.answer} starts at {self.other.answer_at(first)}."
            return (
                cause or f"{self.Them} starts its loop too late on this input.",
                f"{self.on}, the loop starts at index {value(start)}, so index {k} is never "
                f"read.{holds}",
                start,
            )
        for jump in up:
            change = next(c for c in jump.changes if c.name == index)
            if change.before is not None and change.before < k < change.after:
                return (
                    cause or f"{self.Them} skips an element on this input.",
                    f"{self.on}, {index} goes from {change.before} to {change.after}, so index "
                    f"{k} is never read.",
                    jump,
                )
        return (
            cause or f"{self.Them} skips an element on this input.",
            f"{self.on}, index {k} is never read.",
            None,
        )

    def _skipped_everywhere(self) -> str | None:
        """The general rule for what is skipped, checked on arrays of several lengths."""
        loop = "Your loop" if self.them == "code" else "The loop in your logic"
        skipped, strides = [], set()
        for size in range(2, 7):
            for array in (list(range(1, size + 1)), list(range(size, 0, -1))):
                ours, theirs = self.probe(array)
                if theirs.result.runtime_error or ours.result.runtime_error:
                    return None
                read = theirs.handled()
                skipped.append((size, set(ours.handled()) - set(read)))
                looped = sorted(
                    {
                        x.index
                        for s in theirs.result.steps
                        for x in s.active_indices
                        if s.loops and x.array == theirs.array and x.access == "read"
                    }
                )
                strides |= {b - a for a, b in zip(looped, looped[1:])}
        if all(gone == {0} for _, gone in skipped):
            return f"{self.Them} never reads the first element."
        if all(gone == {1} for _, gone in skipped):
            return f"{self.Them} skips the second element."
        if all(gone == {0, size - 1} for size, gone in skipped):
            return f"{self.Them} never reads the first or the final element."
        for count in (1, 2, 3):
            if all(gone == set(range(max(size - count, 1), size)) for size, gone in skipped):
                last = "the final element" if count == 1 else f"the last {count} elements"
                if not all(gone == set(range(1, size)) for size, gone in skipped):
                    return f"{loop} stops before {last}."
        if len(strides) == 1 and (stride := strides.pop()) > 1:
            return f"{self.Them} moves {stride} places at a time, so it skips elements."
        if all(gone == set(range(1, size)) for size, gone in skipped):
            return f"{self.Them} reads only the first element."
        return None

    # Different starting values

    def _start(self):
        mine, theirs = _first_setter(self.baseline), _first_setter(self.other)
        if not mine or not theirs or mine.loops or theirs.loops:
            return None
        ours, value = self.baseline.answer_at(mine), self.other.answer_at(theirs)
        if ours == value:
            return None
        return (
            f"{self.Them} starts with a different value from {self.us_text}.",
            f"{self.on}, {self.other.answer} starts at {value}. {SUBJECT[self.us]} starts "
            f"at {ours}.",
            theirs,
        )

    # Elements that were read but handled differently

    def _answer(self):
        k = self.split.element
        theirs = self.other.handled()[k]
        after = self.split.other_at.answer
        answer = self.other.answer
        us, at = SUBJECT[self.us], f"{self.on}, at index {k}"
        expects = f"{us} has {self.split.baseline_at.answer} here."
        pattern = self._always_prints()

        # The answer holds a value that never came from the array.
        setter = _setter(self.other, theirs)
        if after not in self.array and setter and not setter.active_indices and not setter.loops:
            kept = _setter(self.other) is setter
            rest = "is never replaced" if kept else f"is still {after} at index {k}"
            return (
                pattern or f"{self.Them} starts with a value that may not be in the array.",
                f"{self.on}, {answer} starts at {after} and {rest}. {expects}",
                setter,
            )

        def checks(trace: Trace, last: Step) -> list[Step]:
            rounds = _round(trace, last)
            header = {s.step for s in loop_checks(trace)}
            return [s for s in rounds if s.condition and s.step not in header]

        def change(trace: Trace, last: Step) -> Step | None:
            found = _setter(trace, last)
            return found if found and found.step in {s.step for s in _round(trace, last)} else None

        ours = self.baseline.handled()[k]
        my_check, their_check = checks(self.baseline, ours), checks(self.other, theirs)
        my_change, their_change = change(self.baseline, ours), change(self.other, theirs)

        if changed := next((s for s in their_check if s.changes), None):
            name = changed.changes[0].name
            return (
                f"{self.Them} changes {name} inside a condition instead of comparing.",
                f"{at}, {changed.expression} sets {name} to {changed.changes[0].after}. {expects}",
                changed,
            )
        if len(my_check) == len(their_check) == 1:
            mine, other = my_check[0], their_check[0]
            if mine.condition.result != other.condition.result:
                effect = f"{answer} becomes {after}" if their_change else f"{answer} stays {after}"
                return (
                    pattern or f"{self.Them} makes a different decision from {OWNER[self.us]} check.",
                    f"{at}, {_values(other.condition)}, so {effect}. {expects}",
                    other,
                )
        if their_change:
            keeps = "" if my_change else " without the check that decides it"
            return (
                pattern or f"{self.Them} stores the wrong value in {answer}{keeps}.",
                f"{at}, {their_change.expression} sets {answer} to {after}. {expects}",
                their_change,
            )
        if pattern:
            prints = [s for s in self.other.result.steps if s.operation == "output"]
            return (
                pattern,
                f"{self.on}, it prints {self.other.result.printed_values[0]}.",
                prints[-1],
            )
        return None

    def pattern(self) -> str | None:
        if len(self.outcomes) < 50:
            return None
        for text, value in self.patterns:
            if all(not o.other[0] and list(o.other[1:]) == value(o.values) for o in self.outcomes):
                return text
        return None

    def _always_prints(self) -> str | None:
        if self.known:
            return f"{self.Them} {text}." if (text := self.pattern()) else None
        shown = [(o.array, o.right, o.other) for o in self.outcomes]
        if len(shown) < 50 or any(other[0] or len(other) != 2 for _, _, other in shown):
            return None
        for text, value in PRINTED:
            if all(other[1] == value(array, right) for array, right, other in shown):
                return f"{self.Them} prints {text} on every tested input."
        return None
