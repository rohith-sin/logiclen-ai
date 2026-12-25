"""Lines up three traces so they can be played together.

Versions take different numbers of steps, so step 4 of one says nothing about step 4 of
another. The traces are matched by what happens instead: setting up, handling a[k], leaving
the loop, printing. In each part, checks play with checks and updates with updates, and a
version with nothing to do waits.

If one version goes through the array in another order, elements cannot be matched, so loop
rounds are matched by number. That is only for display and never makes a version wrong.
"""

import re
from collections import deque

from ..execution.trace import Step
from .divergence import Trace
from .explain import loop_checks
from .report import Divergence, Event, Frame, Version

SETUP, FINISH = -1, 10**9

# Which event plays first when versions are ready for different ones.
IN_ROUND = {"check": 0, "other": 1, "compare": 2, "error": 2, "update": 3, "output": 4, "advance": 5}
IN_SETUP = {"other": 0, "check": 1, "compare": 1, "error": 1, "update": 2, "advance": 3, "output": 4}


def loop_index(trace: Trace) -> str | None:
    """The student's own loop variable, such as "i"."""
    checks = loop_checks(trace)
    if not checks:
        return None
    first = trace.result.steps[0]
    given = first.variables.keys() | first.arrays.keys()
    names = re.findall(r"[A-Za-z_]\w*", checks[0].condition.expression)
    return next((n for n in names if n not in given), None)


class _Track:
    """One version's trace, cut into parts that can be matched."""

    def __init__(self, trace: Trace, size: int):
        self.trace, self.index = trace, loop_index(trace)
        self.sorts = trace.family.result == "array"
        self.moves = {self.index, *(trace.range_ends() or ())}
        self.printing = trace.printing_loops() if self.sorts else set()
        self.checks = {s.step for s in loop_checks(trace)}
        self.answer = trace.answer.split("[")[0] if trace.answer else None
        self.steps = trace.result.steps[1:]
        # Nobody needs to watch a thousand equal rounds of a loop that never ends.
        keep = 5 * (size + 2)
        if trace.result.status == "limit_exceeded" and len(self.steps) > keep + 4:
            self.steps = self.steps[:keep] + self.steps[-4:]
        self.chunks = self._chunks()

    def _chunks(self) -> list[tuple[str, list[Step]]]:
        """Setup, then each round of an outer loop, then what follows the last loop."""
        chunks: list[tuple[str, list[Step]]] = [("setup", [])]
        last = None
        for step in self.steps:
            here = (step.loops[0].line, step.loops[0].iteration) if step.loops else None
            if here and here[0] in self.printing:
                here = None  # printing the result is not a round of the sort
            if here:
                if here != last:
                    chunks.append(("round", []))
                last = here
            elif last or (step.operation == "output" and chunks[-1][0] == "setup"):
                chunks.append(("after", []))
                last = None
            chunks[-1][1].append(step)
        return chunks

    def reads(self, steps: list[Step]) -> list[int]:
        return [x.index for s in steps for x in s.active_indices
                if x.array == self.trace.array and x.access != "write"]  # fmt: skip

    def in_order(self) -> bool:
        """True if the array is gone through from left to right."""
        seen = list(self.trace.handled())
        return seen == sorted(seen)

    def parts(self, by_element: bool) -> dict[int, list[Step]]:
        parts: dict[int, list[Step]] = {}
        seen: set[int] = set()
        last = SETUP
        for place, (kind, steps) in enumerate(self.chunks):
            if kind == "setup":
                key = SETUP
            elif kind == "after":
                key = FINISH if place == len(self.chunks) - 1 else last
            elif not by_element:
                key = last + 1 if last != SETUP else 1
            else:
                read = self.reads(steps)
                new = next((k for k in read if k not in seen), last)
                seen.update(read)
                if not read:  # often the check that ends the loop
                    new = steps[0].variables.get(self.index)
                    new = new if new is not None and new > last else last + 1
                key = max(new, last)  # going back over the array adds to the last part
            parts.setdefault(key, []).extend(steps)
            last = key
        return parts

    def event(self, step: Step) -> Event:
        if step.error:
            return "error"
        if step.operation == "output":
            return "output"
        if step.condition:
            return "check" if step.step in self.checks else "compare"
        names = {c.name for c in step.changes}
        if self.answer in names or (self.sorts and self.trace.array in names):
            return "update"
        return "advance" if self.moves & names or self._next_loop(names) else "other"

    def _next_loop(self, names: set[str]) -> bool:
        return self.sorts and bool(names & set(self.trace.subscripts()))


def line_up(traces: dict[Version, Trace], size: int) -> list[Frame]:
    """The shared timeline. Every frame says where each version is."""
    tracks = {name: _Track(trace, size) for name, trace in traces.items()}
    # A search that jumps, or a sort that comes back, has rounds rather than elements.
    by_element = all(
        track.trace.family.matched_by == "element" and track.in_order()
        for track in tracks.values()
    )
    parts = {name: track.parts(by_element) for name, track in tracks.items()}
    at = {name: trace.result.steps[0] for name, trace in traces.items()}
    frames: list[Frame] = []

    def add(event: Event, key: int, moved: list[Version]) -> None:
        inside = key not in (SETUP, FINISH)
        frames.append(
            Frame(
                event=event,
                element=key if inside and by_element and 0 <= key < size else None,
                round=key if inside and not by_element else None,
                moved=moved,
                steps={name: step.step for name, step in at.items()},
                answers={name: traces[name].answer_at(step) for name, step in at.items()},
            )
        )

    add("start", SETUP, [])
    for key in sorted(set().union(*parts.values())):
        waiting = {name: deque(part.get(key, [])) for name, part in parts.items()}
        order = IN_SETUP if key == SETUP else IN_ROUND
        while ready := {n: tracks[n].event(q[0]) for n, q in waiting.items() if q}:
            event = min(ready.values(), key=order.__getitem__)
            moved = [name for name, kind in ready.items() if kind == event]
            for name in moved:
                at[name] = waiting[name].popleft()
            add(event, key, moved)
    return frames


def frame_of(
    split: Divergence, blamed: str | None, traces: dict[Version, Trace], frames: list[Frame]
) -> int:
    """The first frame where the difference can be seen and the blamed code has run."""
    baseline, other = split.baseline, split.other
    left, right = split.baseline_at.step, split.other_at.step
    if split.kind in ("runtime_error", "never_ends"):
        left = 0
    elif split.element is not None:
        left = _decided(traces[baseline], left)
        if split.kind == "different_answer":
            right = _decided(traces[other], right)
    if blamed:
        steps = traces[other].result.steps
        right = max(right, next((s.step for s in steps if s.expression == blamed), 0))
    return next(
        (
            number
            for number, frame in enumerate(frames)
            if frame.steps[baseline] >= left and frame.steps[other] >= right
        ),
        len(frames) - 1,
    )


def _decided(trace: Trace, last: int) -> int:
    """The step of a round where its answer was settled, before moving to the next element."""
    index = loop_index(trace)
    for step in reversed(trace.result.steps[: last + 1]):
        if step.condition or any(c.name != index for c in step.changes):
            return step.step
    return last
