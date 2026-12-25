"""Causes for searches, the two best values, and sorting.

As in explain.py, a general cause is stated only if it holds on every tested input or on
several other arrays. Everything else describes the one input on screen.
"""

import re
from collections import Counter
from collections.abc import Callable

from ..execution.trace import Step
from ..problems import INT_MIN
from .divergence import Trace
from .explain import (
    MIN_CASES,
    OWNER,
    SUBJECT,
    Explainer,
    Outcome,
    _first_setter,
    _round,
    _setter,
    _values,
    loop_checks,
)
from .registry import Known, engine_of
from .report import Area, Divergence, Explanation

Parts = tuple[str, str, Step | None]


def _places(v: dict) -> list[int]:
    return [i for i, x in enumerate(v["a"]) if x == v["target"]]


def _found(v: dict) -> bool:
    return v["target"] in v["a"]


# What a search printed, if it was the same kind of value on every tested input.
SEARCH_PATTERNS: list[tuple[str, Callable[[dict], list[int]]]] = [
    ("prints -1 on every tested input", lambda v: [-1]),
    (
        "gives the last match instead of the first",
        lambda v: _places(v)[-1:] or [-1],
    ),
    ("prints every match, not only the first", lambda v: _places(v) or [-1]),
    (
        "prints the value that was found instead of its index",
        lambda v: [v["target"]] if _found(v) else [-1],
    ),
    (
        "gives positions that are 1 too high",
        lambda v: [_places(v)[0] + 1] if _found(v) else [-1],
    ),
    (
        "also prints -1 after it has found the target",
        lambda v: [_places(v)[0], -1] if _found(v) else [-1],
    ),
    ("prints no number when the target is not in the array", lambda v: _places(v)[:1]),
    (
        "prints -1 for every element that does not match",
        lambda v: [-1] * _places(v)[0] + [_places(v)[0]] if _found(v) else [-1] * len(v["a"]),
    ),
    (
        "prints -1 for every element that does not match",
        lambda v: [i if x == v["target"] else -1 for i, x in enumerate(v["a"])],
    ),
    (
        "decides after looking at only the first element",
        lambda v: [0] if v["a"][0] == v["target"] else [-1],
    ),
]


def _distinct(v: dict) -> list[int]:
    return sorted(set(v["a"]), reverse=True)


SECOND_PATTERNS: list[tuple[str, Callable[[dict], list[int]]]] = [
    ("prints the largest element", lambda v: [max(v["a"])]),
    (
        "prints the largest element instead of the second largest",
        lambda v: [max(v["a"])] if len(set(v["a"])) > 1 else [-1],
    ),
    ("prints the smallest element", lambda v: [min(v["a"])]),
    (
        "counts a repeated largest value as the second largest",
        lambda v: [sorted(v["a"])[-2]] if len(v["a"]) > 1 else [-1],
    ),
]

SORT_PATTERNS: list[tuple[str, Callable[[dict], list[int]]]] = [
    ("sorts from largest to smallest", lambda v: sorted(v["a"], reverse=True)),
    ("prints the array without sorting it", lambda v: list(v["a"])),
]


class _WithPatterns(Explainer):
    def prints(self) -> str:
        return ", ".join(map(str, self.other.result.printed_values)) or "no number"

    def deciding_step(self) -> Step | None:
        """The step behind the printed value: where the answer was last set, or printed."""
        steps = self.other.result.steps
        names = {self.other.answer} - {None}
        setter = next(
            (s for s in reversed(steps) if s.loops and names & {c.name for c in s.changes}), None
        )
        printed = [s for s in steps if s.operation == "output"]
        # The first number that is wrong, or one too many.
        mine, theirs = (t.result.printed_values for t in (self.baseline, self.other))
        same = next((k for k, (x, y) in enumerate(zip(mine, theirs)) if x != y), len(mine))
        if not setter and len(printed) == len(theirs) and same < len(printed):
            return printed[same]
        inside = next((s for s in printed if s.loops), None)
        return setter or inside or (printed[-1] if printed else None)

    def by_pattern(self) -> Parts | None:
        if not (text := self.pattern()):
            return None
        right = ", ".join(map(str, self.baseline.result.printed_values)) or "no number"
        return (
            f"{self.Them} {text}.",
            f"{self.on}, it prints {self.prints()}. {SUBJECT[self.us]} prints {right}.",
            self.deciding_step(),
        )

    def assigns_in_condition(self) -> Parts | None:
        """Such as if (a[i] = target), which stores a value and does not compare."""
        step = next(
            (s for s in self.other.result.steps if s.condition and any(
                c.name == self.other.array or "=" in (s.expression or "") and "++" not in s.expression
                and "--" not in s.expression for c in s.changes
            )),
            None,
        )  # fmt: skip
        if not step:
            return None
        change = step.changes[0]
        name = change.name if change.index is None else f"{change.name}[{change.index}]"
        return (
            f"{self.Them} changes {name.split('[')[0]} inside a condition instead of comparing.",
            f"{self.on}, {step.expression} sets {name} to {change.after}.",
            step,
        )

    def different_decision(self) -> Parts | None:
        """The first time both check the same two values and decide differently."""

        def checks(trace: Trace) -> list[Step]:
            loops = {s.step for s in loop_checks(trace)}
            return [
                s for s in trace.result.steps
                if s.condition and s.condition.comparisons and s.step not in loops
            ]  # fmt: skip

        def place(step: Step) -> list[int]:
            return [x.index for x in step.active_indices]

        def numbers(step: Step) -> list[set[int]]:
            return [{c.left, c.right} for c in step.condition.comparisons[:1]]

        for mine, theirs in zip(checks(self.baseline), checks(self.other)):
            if place(mine) != place(theirs) or numbers(mine) != numbers(theirs):
                return None
            if mine.condition.result != theirs.condition.result:
                verdict = "true" if mine.condition.result else "false"
                return (
                    f"{self.Them} makes a different decision from {OWNER[self.us]} check.",
                    f"{self.on}, {_values(theirs.condition)}. In {self.us_text}, "
                    f"{mine.condition.expression} is {verdict} here.",
                    theirs,
                )
        return None


class CollectExplainer(_WithPatterns):
    """For a loop that builds up a total or a count."""

    def find_cause(self) -> Parts | None:
        return (
            self._assigns_instead()
            or self._never_reads()
            or self._wrong_start()
            or super().find_cause()
        )

    def _area(self, step: Step | None) -> Area:
        return "update" if step and step.operation == "evaluate" else super()._area(step)

    def _assigns_instead(self) -> Parts | None:
        found = self.assigns_in_condition()
        # "(x = a[i]) > 0" also assigns, but it does compare.
        return found if found and not found[2].condition.comparisons else None

    def _wrong_start(self) -> Parts | None:
        """The loop does the same work, but on top of another starting value."""
        mine, theirs = _first_setter(self.baseline), _first_setter(self.other)
        if not mine or not theirs or mine.loops or theirs.loops:
            return None
        ours, value = self.baseline.answer_at(mine), self.other.answer_at(theirs)
        results = [t.result.printed_values for t in (self.baseline, self.other)]
        if ours is None or value is None or ours == value or [len(r) for r in results] != [1, 1]:
            return None
        gap = value - ours
        if results[1][0] - results[0][0] != gap:
            return None
        always = all(
            not o.other[0] and len(o.other) == len(o.baseline) == 2
            and o.other[1] - o.baseline[1] == gap for o in self.outcomes
        )  # fmt: skip
        name = self.other.answer
        if always and len(self.outcomes) >= 50:
            way = f"{abs(gap)} too {'high' if gap > 0 else 'low'}"
            cause = f"{self.Them} starts {name} at {value}, so every result is {way}."
        else:
            cause = self._always_prints() or (
                f"{self.Them} starts with a different value from {self.us_text}."
            )
        return (
            cause,
            f"{self.on}, {name} starts at {value}. {SUBJECT[self.us]} starts at {ours}.",
            theirs,
        )

    def _never_reads(self) -> Parts | None:
        """The loop runs, but the check or the total uses something else, such as the index."""
        theirs = self.other
        if self.baseline.handled() and not theirs.handled() and theirs.result.printed_values:
            blamed = next(
                (s for s in theirs.result.steps
                 if s.loops and s.condition and s not in loop_checks(theirs)), _setter(theirs)
            )  # fmt: skip
            if not blamed or not blamed.loops:
                return None
            longer = self.probe([3, 1, 2])[1]
            if longer.handled() or longer.result.runtime_error:
                return None
            what = f" {_values(blamed.condition)}." if blamed.condition else (
                f" {blamed.expression} uses no element."
            )
            return (
                self._always_prints()
                or f"{self.Them} never looks at the elements of the array.",
                f"{self.on}, the loop runs, but it reads no element.{what}",
                blamed,
            )
        return None

    def _answer(self) -> Parts | None:
        return (
            self._not_stored()
            or self._reset()
            or self._different_check()
            or self._left_out()
            or super()._answer()
        )

    def _in_round(self, trace: Trace) -> list[Step]:
        return _round(trace, trace.handled()[self.split.element])

    def _not_stored(self) -> Parts | None:
        """Such as "sum + a[i];", which works out a value and forgets it."""
        step = next(
            (s for s in self._in_round(self.other) if s.operation == "evaluate" and s.loops), None
        )
        if not step or any(
            c.name == self.other.answer for s in self._in_round(self.other) for c in s.changes
        ):
            return None
        return (
            f"{self.Them} works out a value but does not store it.",
            f"{self.on}, {step.expression} at index {self.split.element} changes nothing, so "
            f"{self.other.answer} stays {self.split.other_at.answer}.",
            step,
        )

    def _reset(self) -> Parts | None:
        """A step inside the loop that puts the starting value back, such as "sum = 0"."""
        name = self.other.answer
        for step in self.other.result.steps:
            change = next((c for c in step.changes if c.name == name), None)
            if not step.loops or not change or change.before in (None, change.after):
                continue
            if re.fullmatch(rf"(int )?{name} = 0", step.expression or ""):
                return (
                    f"{self.Them} sets {name} back to 0 inside the loop.",
                    f"{self.on}, {step.expression} changes {name} from {change.before} to 0, so "
                    "what came before is lost.",
                    step,
                )
        return None

    def _checks(self, trace: Trace) -> list[Step]:
        header = {s.step for s in loop_checks(trace)}
        return [s for s in self._in_round(trace) if s.condition and s.step not in header]

    def _different_check(self) -> Parts | None:
        mine, theirs = self._checks(self.baseline), self._checks(self.other)
        starts = [_first_setter(t) for t in (self.baseline, self.other)]
        if not mine or not theirs or not all(starts):
            return None
        same_start = self.baseline.answer_at(starts[0]) == self.other.answer_at(starts[1])
        if not same_start or mine[-1].condition.result == theirs[-1].condition.result:
            return None
        k, name, after = self.split.element, self.other.answer, self.split.other_at.answer
        moved = any(c.name == name for s in self._in_round(self.other) for c in s.changes)
        return (
            self._always_prints()
            or f"{self.Them} makes a different decision from {OWNER[self.us]} check.",
            f"{self.on}, at index {k}, {_values(theirs[-1].condition)}, so {name} "
            f"{'becomes' if moved else 'stays'} {after}. {SUBJECT[self.us]} has "
            f"{self.split.baseline_at.answer} here.",
            theirs[-1],
        )

    def _left_out(self) -> Parts | None:
        """A check that the other version does not have, and that keeps an element out."""
        theirs = self._checks(self.other)
        if self._checks(self.baseline) or not theirs or theirs[-1].condition.result:
            return None
        if any(c.name == self.other.answer for s in self._in_round(self.other) for c in s.changes):
            return None
        return (
            self._always_prints()
            or f"{self.Them} leaves out some elements, which {self.us_text} does not.",
            f"{self.on}, at index {self.split.element}, {_values(theirs[-1].condition)}, so the "
            f"element is left out. {SUBJECT[self.us]} has {self.split.baseline_at.answer} here.",
            theirs[-1],
        )


class FindExplainer(_WithPatterns):
    patterns = SEARCH_PATTERNS
    fails_when = [
        ("the target is not in the array", lambda v: not _found(v)),
        ("the target is in the array", _found),
        ("the target appears more than once", lambda v: len(_places(v)) > 1),
        ("the only match is the last element", lambda v: _places(v) == [len(v["a"]) - 1]),
        ("the first match is the last element", lambda v: _places(v)[:1] == [len(v["a"]) - 1]),
        ("the first match is the first element", lambda v: _places(v)[:1] == [0]),
        ("the only match is the first element", lambda v: _places(v) == [0]),
    ]

    def find_cause(self) -> Parts | None:
        parts = self.assigns_in_condition() or self.by_pattern() or self.absent()
        if not parts and self.split.kind == "not_checked":
            parts = self._skipped()
        return parts or self.different_decision() or self.wrong_number() or self.found_wrong()

    def deciding_step(self) -> Step | None:
        """If only this version leaves its loop early, that decided which match it gives."""

        def leaves(trace: Trace) -> Step | None:
            steps = trace.result.steps
            return next((s for s in steps if s.operation in ("break", "return") and s.loops), None)

        early = leaves(self.other)
        return early if early and not leaves(self.baseline) else super().deciding_step()

    def absent(self) -> Parts | None:
        """A fixed value other than -1 when the target is not there."""
        if _found(self.values) or not self.other.result.printed_values:
            return None
        gone = {o.other for o in self.outcomes if not _found(o.values)}
        rest = [o for o in self.outcomes if _found(o.values)]
        if len(gone) != 1 or any(o.other != o.baseline for o in rest) or not rest:
            return None
        printed = [s for s in self.other.result.steps if s.operation == "output"]
        return (
            f"{self.Them} prints {self.prints()} when the target is not in the array.",
            f"{self.on}, it prints {self.prints()}. {SUBJECT[self.us]} prints "
            f"{', '.join(map(str, self.baseline.result.printed_values)) or 'no number'}.",
            printed[-1],
        )

    def wrong_number(self) -> Parts | None:
        """Prints more or fewer numbers than it should."""
        mine, theirs = (t.result.printed_values for t in (self.baseline, self.other))
        if len(mine) == len(theirs):
            return None
        numbers = {0: "no number", 1: "1 number"}.get(len(theirs), f"{len(theirs)} numbers")
        return (
            f"{self.Them} prints {'more' if len(theirs) > len(mine) else 'fewer'} numbers than "
            f"{self.us_text}.",
            f"{self.on}, it prints {numbers}: {self.prints()}." if theirs
            else f"{self.on}, no number is printed.",
            self.deciding_step(),
        )  # fmt: skip

    def found_wrong(self) -> Parts | None:
        mine, theirs = (t.result.printed_values for t in (self.baseline, self.other))
        if not mine or not theirs or not self.deciding_step():
            return None
        return (
            f"{self.Them} does not give the same position as {self.us_text}.",
            f"{self.on}, it prints {self.prints()}, but {self.us_text} prints "
            f"{', '.join(map(str, mine))}.",
            self.deciding_step(),
        )


class HalvingExplainer(FindExplainer):
    fails_when = [
        *FindExplainer.fails_when[:2],
        ("the target is the last element", lambda v: _places(v) == [len(v["a"]) - 1]),
        ("the target is the first element", lambda v: _places(v) == [0]),
        ("the target is smaller than every element", lambda v: v["target"] < v["a"][0]),
        ("the target is larger than every element", lambda v: v["target"] > v["a"][-1]),
    ]

    def _error(self):
        if self.other.result.status == "limit_exceeded" and (stuck := self.stuck()):
            return stuck
        return super()._error()

    def _ends_at(self, step: Step) -> tuple[int, int] | None:
        names = self.other.range_ends()
        if not names:
            return None
        low, high = (step.variables.get(name) for name in names)
        return None if None in (low, high) else (low, high)

    def stuck(self) -> Parts | None:
        """The same range in two rounds one after the other never gets smaller."""
        checks = loop_checks(self.other)
        for one, two in zip(checks, checks[1:]):
            before, after = self._ends_at(one), self._ends_at(two)
            if before and before == after:
                low, high = self.other.range_ends()
                steps = self.other.result.steps[one.step : two.step]
                looked = next((x.index for s in steps for x in s.active_indices), None)
                changed = [
                    s for s in steps if any(c.name in (low, high) for c in s.changes)
                ]
                again = "" if looked is None else f", and index {looked} is looked at again and again"
                return (
                    f"{self.Them} has a search range that stops getting smaller, so the loop "
                    "never ends.",
                    f"{self.on}, {low} stays {before[0]} and {high} stays {before[1]}{again}.",
                    changed[-1] if changed else one,
                )
        return None

    def find_cause(self) -> Parts | None:
        return (
            self.assigns_in_condition()
            or self.by_pattern()
            or self.absent()
            or self.lost_target()
            or self.different_decision()
            or self.wrong_number()
            or self.found_wrong()
        )

    def lost_target(self) -> Parts | None:
        """Follows the range until it no longer holds the target, or until the loop ends."""
        checks = loop_checks(self.other)
        if not _found(self.values) or not checks or not (names := self.other.range_ends()):
            return None
        place, target = _places(self.values)[0], self.values["target"]
        if any(index == place for index, _ in self.other.looked_at()):
            return None
        low, high = names
        steps = self.other.result.steps
        first = self._ends_at(checks[0])
        if not first:
            return None

        def left_out(ends: tuple[int, int]) -> bool:
            return not ends[0] <= place <= ends[1]

        if left_out(first):
            name = low if place < first[0] else high
            setter = next(
                (s for s in steps if any(c.name == name for c in s.changes)), checks[0]
            )
            return (
                f"{self.Them} starts with a range that leaves out part of the array.",
                f"{self.on}, the search starts with {low} at {first[0]} and {high} at {first[1]}, "
                f"but {target} is at index {place}.",
                setter,
            )
        looked = None
        for step in steps[checks[0].step :]:
            for access in step.active_indices:
                looked = access if access.access == "read" else looked
            ends = self._ends_at(step)
            if ends and left_out(ends) and any(c.name in names for c in step.changes):
                after = "" if looked is None else f" after looking at index {looked.index}"
                return (
                    f"{self.Them} throws away the part of the array where the target is.",
                    f"{self.on}, {step.expression} sets the range to {low} {ends[0]} and {high} "
                    f"{ends[1]}{after}, but {target} is at index {place}.",
                    step,
                )
        last = checks[-1]
        ends = self._ends_at(last)
        if not last.condition.result and ends:
            return (
                f"{self.Them} stops before every possible index has been checked.",
                f"{self.on}, {_values(last.condition)}, so the loop ends, but index {place} "
                f"has not been looked at. {target} is there.",
                last,
            )
        return None


class TwoBestExplainer(_WithPatterns):
    patterns = SECOND_PATTERNS
    fails_when = [
        ("every element is the same", lambda v: len(set(v["a"])) == 1),
        ("there is a second value", lambda v: len(set(v["a"])) > 1),
        ("the largest value appears more than once", lambda v: v["a"].count(max(v["a"])) > 1),
        ("the first element is the largest", lambda v: v["a"][0] == max(v["a"])),
        ("every element is negative", lambda v: max(v["a"]) < 0),
        (
            "there is a second value and the first element is the largest",
            lambda v: len(set(v["a"])) > 1 and v["a"][0] == max(v["a"]),
        ),
        (
            "there is a second value and it is negative",
            lambda v: len(set(v["a"])) > 1 and _distinct(v)[1] < 0,
        ),
    ]

    def find_cause(self) -> Parts | None:
        parts = self.assigns_in_condition() or self.by_pattern() or self._printing()
        if not parts and self.split.kind == "not_checked":
            parts = self._skipped()
        return parts or self.lost_old_largest() or self.no_second() or self.at_element()

    def lost_old_largest(self) -> Parts | None:
        """When a new largest value comes, the old one has to become the second."""
        second = self.other.answer
        if not second:
            return None
        for array in ([1, 2, 3], [2, 5, 9], [1, 4, 6, 8]):
            if self.probe(array)[1].result.printed_values == [array[-2]]:
                return None
        best, indexes = None, set(self.other.subscripts())
        for step in self.other.result.steps:
            for change in step.changes:
                if change.name in {second, *indexes} or None in (change.before, change.after):
                    continue
                if change.index is not None or not step.loops or change.before not in self.array or change.after not in self.array:
                    continue
                seen = self.array[: self.array.index(change.after) + 1]
                if change.after == max(seen) > change.before:
                    best = step, change
                    break
            if best:
                break
        if not best:
            return None
        step, change = best
        # Look at the end of that round, when both variables have been settled.
        line, number = step.loops[0].line, step.loops[0].iteration
        last = [
            s for s in self.other.result.steps
            if s.loops and (s.loops[0].line, s.loops[0].iteration) == (line, number)
        ][-1]  # fmt: skip
        held = self.other.answer_at(last)
        if held == change.before:
            return None
        return (
            f"{self.Them} loses the old largest value when a larger one comes.",
            f"{self.on}, {change.name} goes from {change.before} to {change.after}, but "
            f"{change.before} is not kept: {second} is {held}.",
            step,
        )

    def no_second(self) -> Parts | None:
        if len(set(self.array)) > 1 or not self.outcomes:
            return None
        if any(o.other != o.baseline for o in self.outcomes if len(set(o.array)) > 1):
            return None
        printed = [s for s in self.other.result.steps if s.operation == "output"]
        return (
            f"{self.Them} does not handle an array without a second value.",
            f"{self.on}, it prints {self.prints()} instead of "
            f"{', '.join(map(str, self.baseline.result.printed_values)) or 'no number'}.",
            printed[-1] if printed else None,
        )

    def at_element(self) -> Parts | None:
        """What happened at the element where the two answers part."""
        steps, second = self.other.result.steps, self.other.answer
        printed = self.other.result.printed_values
        starts = next((s for s in steps if any(c.name == second for c in s.changes)), None)
        setters = [s for s in steps if any(c.name == second for c in s.changes)]
        if starts and not starts.loops and steps:
            # It found the second value, then took it for "nothing was found".
            value, held = self.other.answer_at(starts), self.other.answer_at(steps[-1])
            if value == held and [held] == self.baseline.result.printed_values != printed:
                return (
                    f"{self.Them} starts {second} at a value that can also be in the array.",
                    f"{self.on}, {second} is {held} at the end. That is also the value it starts "
                    f"with, so it prints {self.prints()}, as if no second value was found.",
                    starts,
                )
        if starts and len(setters) == 1 and not starts.loops:
            value = self.other.answer_at(starts)
            if value not in self.array and printed == [value]:
                return (
                    f"{self.Them} starts with a value that is not always replaced.",
                    f"{self.on}, {second} starts at {value} and never changes, so it prints "
                    f"{', '.join(map(str, printed))}.",
                    starts,
                )
        if decision := self.different_decision():
            return decision
        if self.split.kind != "different_answer":
            return None
        k = self.split.element
        end = self.other.handled()[k]
        line = (end.loops[0].line, end.loops[0].iteration) if end.loops else None
        setter = next(
            (
                s for s in setters
                if s.loops and (s.loops[0].line, s.loops[0].iteration) == line
            ),
            None,
        )  # fmt: skip
        ours, theirs = self.split.baseline_at.answer, self.split.other_at.answer
        what = f"{setter.expression} sets {second} to {theirs}" if setter else f"{second} stays {theirs}"
        return (
            f"{self.Them} does not keep the same second value as {self.us_text}.",
            f"{self.on}, at index {k}, {what}. {SUBJECT[self.us]} has {ours} here.",
            setter or starts,
        )


class SortExplainer(_WithPatterns):
    patterns = SORT_PATTERNS
    fails_when = [
        ("the array is not sorted already", lambda v: v["a"] != sorted(v["a"])),
        ("the last element is not the largest", lambda v: v["a"][-1] != max(v["a"])),
        ("the first element is not the smallest", lambda v: v["a"][0] != min(v["a"])),
        ("a value appears more than once", lambda v: len(set(v["a"])) < len(v["a"])),
    ]

    def find_cause(self) -> Parts | None:
        return (
            self.assigns_in_condition()
            or self.lost_value()
            or self.by_pattern()
            or self.print_count()
            or self.never_compared()
            or self.different_decision()
            or self.too_few_rounds()
        )

    def deciding_step(self) -> Step | None:
        """The comparison of two elements. Printing a sorted array cannot put it in order."""
        checks = {s.step for s in loop_checks(self.other)}
        compared = [
            s for s in self.other.result.steps
            if s.condition and s.step not in checks and len(s.active_indices) > 1
        ]  # fmt: skip
        return compared[0] if compared else super().deciding_step()

    def _arrays(self, trace: Trace) -> list[tuple[Step, list[int]]]:
        return [(s, s.arrays.get(trace.array, [])) for s in trace.result.steps]

    def lost_value(self) -> Parts | None:
        """A swap without a third variable leaves one value twice and loses the other."""
        whole = Counter(self.array)
        states = self._arrays(self.other)
        if Counter(states[-1][1]) == whole:
            return None
        last_whole = max(i for i, (_, now) in enumerate(states) if Counter(now) == whole)
        step, now = states[last_whole + 1]
        gone = next(iter((whole - Counter(states[-1][1])).elements()))
        change = next((c for c in step.changes if c.index is not None), None)
        if change is None:
            return None
        failing = [o for o in self.outcomes if o.other != o.baseline and not o.other[0]]
        always = len(failing) >= MIN_CASES and all(
            Counter(o.other[1:]) != Counter(o.array) for o in failing
        )
        when = "when it swaps" if always else "on this input"
        return (
            f"{self.Them} loses a value {when}.",
            f"{self.on}, {step.expression} puts {change.after} at index {change.index}, where "
            f"{change.before} was. At the end, {gone} is missing.",
            step,
        )

    def print_count(self) -> Parts | None:
        theirs = self.other.result.printed_values
        if len(theirs) == len(self.array):
            return None
        printed = [s for s in self.other.result.steps if s.operation == "output"]
        count = {0: "no number", 1: "1 number"}.get(len(theirs), f"{len(theirs)} numbers")
        more = "more" if len(theirs) > len(self.array) else "fewer"
        return (
            f"{self.Them} prints {more} numbers than the array has.",
            f"{self.on}, it prints {count}, but the array has {len(self.array)}.",
            printed[-1] if printed else None,
        )

    def _compared(self, trace: Trace) -> set[int]:
        return {
            x.index for s in trace.result.steps if s.condition and s.loops
            for x in s.active_indices if x.array == trace.array
        }  # fmt: skip

    def never_compared(self) -> Parts | None:
        gone = []
        for size in range(2, 7):
            theirs = self.probe(list(range(size, 0, -1)))[1]
            if theirs.result.runtime_error:
                return None
            gone.append((size, set(range(size)) - self._compared(theirs)))
        # Two elements may never be compared at all, so longer arrays decide.
        longer = gone[1:]
        if all(missing == {size - 1} for size, missing in longer):
            place, name = len(self.array) - 1, "the final element"
        elif all(missing == {0} for _, missing in longer):
            place, name = 0, "the first element"
        else:
            return None
        checks = [
            s for s in loop_checks(self.other)
            if s.loops and s.loops[0].line not in self.other.printing_loops()
        ]  # fmt: skip
        ended = next((s for s in checks if len(s.loops) > 1 and not s.condition.result), None)
        ended = ended or next((s for s in checks if not s.condition.result), None)
        if place == 0:
            starts = [s for s in self.other.result.steps if len(s.loops) <= 1 and s.changes]
            names = set(self.other.subscripts())
            ended = next((s for s in starts if names & {c.name for c in s.changes}), ended)
        why = (
            f" The inner loop ends when {_values(ended.condition)}."
            if place and ended and ended.condition and len(ended.loops) > 1 else ""
        )  # fmt: skip
        return (
            f"{self.Them} never compares {name}.",
            f"{self.on}, index {place} is never compared with its neighbour.{why}",
            ended,
        )

    def too_few_rounds(self) -> Parts | None:
        """Every decision was right, but the loops ended while values were still out of place."""
        rounds = self.other.rounds()
        end = rounds[-1].arrays[self.other.array] if rounds else list(self.array)
        if end == sorted(self.array):
            return None
        needed = len(self.baseline.rounds())
        if len(rounds) >= needed:
            return None
        printing = self.other.printing_loops()
        checks = [
            s for s in loop_checks(self.other)
            if len(s.loops) == 1 and s.loops[0].line not in printing and not s.condition.result
        ]  # fmt: skip
        left = next(
            (s for s in self.other.result.steps if s.operation == "break" and len(s.loops) == 1), None
        )
        count = f"{len(rounds)} round{'' if len(rounds) == 1 else 's'}"
        why = f" because {_values(checks[-1].condition)}" if checks and not left else ""
        return (
            f"{self.Them} stops sorting too early.",
            f"{self.on}, it stops after {count}{why}. The array is then {end}, which is not sorted.",
            left or (checks[-1] if checks else None),
        )


def explain(
    baseline: Trace,
    other: Trace,
    split: Divergence,
    values: dict,
    outcomes: list[Outcome],
    probe: Callable[[dict], tuple[Trace, Trace]],
    known: Known | None = None,
) -> Explanation:
    """Why two versions differ on one input. The kind of algorithm decides what to look for."""
    explainer = engine_of(baseline.shape).explainer
    found = explainer(baseline, other, split, values, outcomes, probe, known).explain()
    if baseline.family.names_int_min:
        # No input of this problem holds a value this small, so it is always a starting value.
        found.example = found.example.replace(str(INT_MIN), "INT_MIN")
    return found
