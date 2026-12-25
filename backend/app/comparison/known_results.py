"""Typical wrong results of single problems, so that a mistake can be named exactly.

Each sentence says what was printed on every tested input. It never guesses at the reason. The
four problems added before them keep theirs beside their explainers in causes.py.
"""

from .causes import _found, _places
from .inputs import arrays_with_targets
from .registry import KNOWN, Known


def _negative(v: dict) -> bool:
    return min(v["a"]) < 0


def _single(v: dict) -> bool:
    return len(v["a"]) == 1


_FIRST_MATTERS = ("the first element is not 0", lambda v: v["a"][0] != 0)
_LAST_MATTERS = ("the last element is not 0", lambda v: v["a"][-1] != 0)


def _odd(v: dict) -> list[int]:
    return [x for x in v["a"] if x % 2]


def _even(v: dict) -> list[int]:
    return [x for x in v["a"] if x % 2 == 0]


KNOWN |= {
    "smallest-element": Known(
        [
            ("prints the largest element on every tested input", lambda v: [max(v["a"])]),
            ("prints the first element on every tested input", lambda v: [v["a"][0]]),
            ("prints the last element on every tested input", lambda v: [v["a"][-1]]),
            (
                "prints the position of the smallest element instead of its value",
                lambda v: [v["a"].index(min(v["a"]))],
            ),
            ("prints 0 on every tested input", lambda v: [0]),
        ],
        [
            ("every element is above 0", lambda v: min(v["a"]) > 0),
            (
                "the last element is smaller than all the others",
                lambda v: len(v["a"]) > 1 and v["a"][-1] < min(v["a"][:-1]),
            ),
            (
                "the first element is smaller than all the others",
                lambda v: len(v["a"]) > 1 and v["a"][0] < min(v["a"][1:]),
            ),
            ("the array has one element", _single),
        ],
    ),
    "sum-of-array": Known(
        [
            ("prints only the last element on every tested input", lambda v: [v["a"][-1]]),
            ("prints only the first element on every tested input", lambda v: [v["a"][0]]),
            (
                "adds up the indexes instead of the elements",
                lambda v: [sum(range(len(v["a"])))],
            ),
            ("prints the number of elements instead of their total", lambda v: [len(v["a"])]),
            ("prints 0 on every tested input", lambda v: [0]),
            ("adds up only the elements above 0", lambda v: [sum(x for x in v["a"] if x > 0)]),
            ("adds up only the even elements", lambda v: [sum(_even(v))]),
            (
                "prints a total that is 1 too high on every tested input",
                lambda v: [sum(v["a"]) + 1],
            ),
            ("counts the first element twice", lambda v: [sum(v["a"]) + v["a"][0]]),
            ("prints the average instead of the total", lambda v: [int(sum(v["a"]) / len(v["a"]))]),
        ],
        [
            _FIRST_MATTERS,
            _LAST_MATTERS,
            ("some element is negative", _negative),
            ("the array has more than one element", lambda v: not _single(v)),
        ],
    ),
    "count-even": Known(
        [
            ("counts the odd elements instead of the even ones", lambda v: [len(_odd(v))]),
            ("counts every element, even or odd", lambda v: [len(v["a"])]),
            ("adds up the even elements instead of counting them", lambda v: [sum(_even(v))]),
            ("prints 0 on every tested input", lambda v: [0]),
            (
                "prints a count that is 1 too high on every tested input",
                lambda v: [len(_even(v)) + 1],
            ),
            (
                "counts only the odd elements above 0",
                lambda v: [sum(x > 0 for x in _odd(v))],
            ),
            ("never counts higher than 1", lambda v: [min(1, len(_even(v)))]),
            ("counts only the even elements above 0", lambda v: [sum(x > 0 for x in _even(v))]),
        ],
        [
            ("the first element is even", lambda v: v["a"][0] % 2 == 0),
            ("the last element is even", lambda v: v["a"][-1] % 2 == 0),
            ("some element is even", lambda v: bool(_even(v))),
            ("there is more than one even element", lambda v: len(_even(v)) > 1),
            ("some element is odd", lambda v: bool(_odd(v))),
            ("some element is an odd negative number", lambda v: any(x < 0 for x in _odd(v))),
        ],
    ),
    "count-occurrences": Known(
        [
            (
                "prints -1 instead of 0 when the target is not in the array",
                lambda v: [len(_places(v)) or -1],
            ),
            (
                "counts the elements that do not equal the target",
                lambda v: [len(v["a"]) - len(_places(v))],
            ),
            ("counts every element, whatever its value", lambda v: [len(v["a"])]),
            ("prints 0 on every tested input", lambda v: [0]),
            (
                "prints a count that is 1 too high on every tested input",
                lambda v: [len(_places(v)) + 1],
            ),
            ("never counts higher than 1", lambda v: [min(1, len(_places(v)))]),
            (
                "adds up the matching elements instead of counting them",
                lambda v: [len(_places(v)) * v["target"]],
            ),
            (
                "gives the last position of the target instead of how often it appears",
                lambda v: _places(v)[-1:] or [0],
            ),
            (
                "gives the last position of the target instead of how often it appears",
                lambda v: _places(v)[-1:] or [-1],
            ),
            (
                "gives the first position of the target instead of how often it appears",
                lambda v: _places(v)[:1] or [-1],
            ),
        ],
        [
            ("the target appears more than once", lambda v: len(_places(v)) > 1),
            ("the target is in the array", _found),
            ("the target is not in the array", lambda v: not _found(v)),
            ("the first element is the target", lambda v: v["a"][0] == v["target"]),
            ("the last element is the target", lambda v: v["a"][-1] == v["target"]),
        ],
        arrays_with_targets,
    ),
    "last-occurrence": Known(
        [
            ("prints -1 on every tested input", lambda v: [-1]),
            ("gives the first match instead of the last", lambda v: _places(v)[:1] or [-1]),
            ("prints every match, not only the last", lambda v: _places(v) or [-1]),
            (
                "prints the value that was found instead of its index",
                lambda v: [v["target"]] if _found(v) else [-1],
            ),
            (
                "gives positions that are 1 too high",
                lambda v: [_places(v)[-1] + 1] if _found(v) else [-1],
            ),
            (
                "prints how many matches there are instead of the last position",
                lambda v: [len(_places(v))],
            ),
            (
                "finds the target only when it is the last element",
                lambda v: [len(v["a"]) - 1] if v["a"][-1] == v["target"] else [-1],
            ),
            (
                "finds the target only when it is the first element",
                lambda v: [0] if v["a"][0] == v["target"] else [-1],
            ),
            (
                "prints no number when the target is not in the array",
                lambda v: _places(v)[-1:],
            ),
            (
                "prints -1 for every element that does not match",
                lambda v: [i if x == v["target"] else -1 for i, x in enumerate(v["a"])],
            ),
        ],
        [
            ("the target is not in the array", lambda v: not _found(v)),
            ("the target is in the array", _found),
            ("the target appears more than once", lambda v: len(_places(v)) > 1),
            ("the last element is the target", lambda v: v["a"][-1] == v["target"]),
            ("the only match is the first element", lambda v: _places(v) == [0]),
        ],
    ),
}
