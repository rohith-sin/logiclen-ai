"""Test inputs for finding counterexamples, simplest first."""

import random
from collections.abc import Iterator
from functools import lru_cache
from itertools import permutations, product

from ..problems import INT_MAX, INT_MIN, Problem

_SMALL = (1, 2, 3, 0, -1, -2, -3)

Values = dict[str, int | list[int]]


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


@lru_cache
def _with_targets(max_length: int) -> tuple[tuple[tuple[int, ...], int], ...]:
    """Every small array with every value in it, and one that is not in it."""
    small = [p for size in (1, 2, 3) for p in product((1, 2, 3), repeat=size)]
    small += [(4, 8, 6, 2), (5, 5, 1, 5), (2, 2, 2, 2), (0, 7, 0), (-1, 4, -1), (-2, -1), (0,)]
    small += [(9, 7, 5, 3, 1), (1, 2, 1, 2, 1), (3, -3, 3, -3)]
    rng = random.Random(2026)
    for size in (5, 6, 8, 11, max_length):
        for spread in (4, 50):
            small.append(tuple(rng.randint(-spread, spread) for _ in range(size)))
    pairs = []
    for array in small:
        absent = next(x for x in (4, 5, 60, 100) if x not in array)
        pairs += [(array, target) for target in [*dict.fromkeys(array), absent]]
    pairs += [((INT_MIN, INT_MAX), INT_MAX), ((INT_MAX,), INT_MIN), ((1, 2), 0), ((1, 2), -1)]
    return tuple(sorted(pairs, key=lambda p: (len(p[0]), _simplicity(p[0]), p[1] not in p[0], p[1])))


@lru_cache
def _sorted_with_targets(max_length: int) -> tuple[tuple[tuple[int, ...], int], ...]:
    """Sorted arrays with every element, and every gap between and around the elements."""
    pairs = []
    for size in [*range(1, 13), 20, max_length]:
        array = tuple(range(2, 2 * size + 1, 2))
        targets = range(1, 2 * size + 2) if size <= 12 else [1, 2, size, 2 * size, 2 * size + 1]
        # Targets that are there come first: they are the easiest to follow.
        pairs += sorted(((array, t) for t in targets), key=lambda p: (p[1] % 2, p[1]))
    rng = random.Random(2026)
    for size in (3, 5, 8, 13, max_length):
        array = tuple(sorted(rng.sample(range(-60, 60), size)))
        pairs += [(array, t) for t in (array[0], array[size // 2], array[-1], -100, 100, array[1] + 1)]
    return tuple(pairs)


@lru_cache
def _to_sort(max_length: int) -> tuple[tuple[int, ...], ...]:
    small = [p for size in (1, 2, 3) for p in product((1, 2, 3), repeat=size)]
    small += [p for p in permutations((1, 2, 3, 4))]
    small += [(2, 2, 1, 1), (1, 2, 2, 1), (0, -1), (-1, -2, -3), (3, 0, -3), (INT_MAX, INT_MIN, 0)]
    arrays = sorted(small, key=_simplicity)
    rng = random.Random(2026)
    for size in range(5, max_length + 1):
        for spread in (3, 40, 40):
            arrays.append(tuple(rng.randint(-spread, spread) for _ in range(size)))
        rising = tuple(range(1, size + 1))
        # The last value has to go all the way to the front, and the other way round.
        arrays += [rising, rising[::-1], (*rising[1:], 1), (size, *rising[:-1])]
    return tuple(arrays)


def test_inputs(problem: Problem) -> Iterator[Values]:
    array = next(spec for spec in problem.inputs if spec.kind == "array")
    if problem.shape in ("find", "halving"):
        make = _with_targets if problem.shape == "find" else _sorted_with_targets
        for values, target in make(array.max_length):
            yield {array.name: list(values), "target": target}
        return
    arrays = _to_sort if problem.shape == "sort" else _arrays
    for values in arrays(array.max_length):
        if all(array.smallest <= value <= array.largest for value in values):
            yield {array.name: list(values)}


test_inputs.__test__ = False  # stops pytest from collecting it
