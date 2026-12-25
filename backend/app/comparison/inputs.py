"""Test inputs for finding counterexamples, simplest first."""

import random
from collections.abc import Iterator
from functools import lru_cache
from itertools import product

from ..problems import INT_MAX, INT_MIN, Problem

_SMALL = (1, 2, 3, 0, -1, -2, -3)


def _simplicity(values: tuple[int, ...]) -> tuple:
    """Short, positive and different numbers are the easiest to follow by hand."""
    return (
        len(values),
        sum(v < 0 for v in values),
        values.count(0),
        len(values) - len(set(values)),
        sum(abs(v) for v in values),
        values,
    )


@lru_cache
def _arrays(max_length: int) -> tuple[tuple[int, ...], ...]:
    small = [p for size in (1, 2, 3) for p in product(_SMALL, repeat=size)]
    small += product((1, 2, 3), repeat=4)
    arrays = sorted(small, key=_simplicity)
    # Starting values such as -1000 or 9999 fail only on numbers beyond them.
    for digits in range(1, 10):
        arrays += [(-(10**digits) - 1,), (10**digits + 1,)]
    arrays += [(INT_MIN,), (INT_MAX,), (INT_MIN, INT_MAX), (INT_MAX, INT_MIN)]
    # A fixed seed keeps the result the same every time.
    rng = random.Random(2026)
    for size in [*range(4, 13), 20, max_length]:
        for _ in range(4):
            arrays.append(tuple(rng.randint(-50, 50) for _ in range(size)))
        arrays += [tuple(range(1, size + 1)), tuple(range(size, 0, -1))]
    return tuple(arrays)


def test_inputs(problem: Problem) -> Iterator[dict[str, int | list[int]]]:
    """Yield inputs for a problem whose only input is one array."""
    (spec,) = problem.inputs
    if spec.kind != "array":
        raise NotImplementedError("Test inputs exist only for array problems so far.")
    for values in _arrays(spec.max_length):
        yield {spec.name: list(values)}


test_inputs.__test__ = False  # stops pytest from collecting it
