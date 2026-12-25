"""Typical solutions for each problem: the reference steps with changes, and C code."""

import array_cases
from app.comparison.reference import REFERENCES
from app.problems import PROBLEMS
from app.schemas import IntendedAlgorithm, Step


def logic(problem_id: str, **changes: str | None) -> IntendedAlgorithm:
    """The verified logic with some steps replaced. None leaves a step out."""
    steps = {**REFERENCES[problem_id], **changes}
    return IntendedAlgorithm(
        **{
            name: Step(evidence="said", status="stated", expression=text)
            if text
            else Step(evidence=None, status="missing", expression=None)
            for name, text in steps.items()
        },
        ambiguities=[],
    )


def problem(problem_id: str):
    return PROBLEMS[problem_id]


FIND = """int pos = -1;
for (int i = 0; i < n; i++) {
    if (a[i] == target) {
        pos = i;
        break;
    }
}
printf("%d", pos);"""

SECOND = """int max = a[0], second = INT_MIN;
for (int i = 1; i < n; i++) {
    if (a[i] > max) {
        second = max;
        max = a[i];
    } else if (a[i] > second && a[i] != max) {
        second = a[i];
    }
}
if (second == INT_MIN) printf("-1%d", 0); else printf("%d", second);""".replace(
    'printf("-1%d", 0)', 'printf("%d", -1)'
)

HALVING = """int low = 0, high = n - 1, pos = -1;
while (low <= high) {
    int mid = (low + high) / 2;
    if (a[mid] == target) {
        pos = mid;
        break;
    }
    if (a[mid] < target)
        low = mid + 1;
    else
        high = mid - 1;
}
printf("%d", pos);"""

SORT = """for (int i = 0; i < n - 1; i++) {
    for (int j = 0; j < n - i - 1; j++) {
        if (a[j] > a[j + 1]) {
            int temp = a[j];
            a[j] = a[j + 1];
            a[j + 1] = temp;
        }
    }
}
for (int i = 0; i < n; i++)
    printf("%d ", a[i]);"""

CODE = {
    "linear-search": FIND,
    "second-largest": SECOND,
    "binary-search": HALVING,
    "bubble-sort": SORT,
}

# Different algorithms, or different ways to write them, that give the right answer.
RIGHT: dict[str, dict[str, str]] = {
    "linear-search": {
        "print and return": 'for (int i = 0; i < n; i++)\n if (a[i] == target) { printf("%d", i); return 0; }\nprintf("%d", -1);',
        "while loop": 'int i = 0;\nwhile (i < n && a[i] != target) i++;\nif (i == n) i = -1;\nprintf("%d", i);',
        "from the right": 'int pos = -1;\nfor (int i = n - 1; i >= 0; i--) if (a[i] == target) pos = i;\nprintf("%d", pos);',
        "flag": 'int found = 0, i;\nfor (i = 0; i < n && !found; i++) if (a[i] == target) found = 1;\nif (found) printf("%d", i - 1); else printf("%d", -1);',
    },
    "second-largest": {
        "two loops": 'int m = a[0];\nfor (int i = 1; i < n; i++) if (a[i] > m) m = a[i];\nint s = -5000;\nfor (int i = 0; i < n; i++) if (a[i] != m && a[i] > s) s = a[i];\nif (s == -5000) s = -1;\nprintf("%d", s);',
        "both from the smallest int": 'int x = INT_MIN, y = INT_MIN;\nfor (int i = 0; i < n; i++) {\n if (a[i] > x) { y = x; x = a[i]; }\n else if (a[i] < x && a[i] > y) y = a[i];\n}\nif (y == INT_MIN) y = -1;\nprintf("%d", y);',
        "sort first": 'for (int i = 0; i < n; i++) for (int j = 0; j < n - 1; j++) if (a[j] < a[j+1]) { int t = a[j]; a[j] = a[j+1]; a[j+1] = t; }\nint k = 1;\nwhile (k < n && a[k] == a[0]) k++;\nif (k == n) printf("%d", -1); else printf("%d", a[k]);',
    },
    "binary-search": {
        "open end": 'int l = 0, h = n;\nwhile (l < h) {\n int m = l + (h - l) / 2;\n if (a[m] < target) l = m + 1; else h = m;\n}\nif (l < n && a[l] == target) printf("%d", l); else printf("%d", -1);',
        "one by one": 'int p = -1;\nfor (int i = 0; i < n; i++) if (a[i] == target) p = i;\nprintf("%d", p);',
        "print and return": 'int low = 0, high = n - 1;\nwhile (low <= high) {\n int mid = (low + high) / 2;\n if (a[mid] == target) { printf("%d", mid); return 0; }\n else if (target < a[mid]) high = mid - 1;\n else low = mid + 1;\n}\nprintf("%d", -1);',
    },
    "bubble-sort": {
        "full inner loop": SORT.replace("n - i - 1", "n - 1"),
        "stops early": 'for (int i = 0; i < n - 1; i++) {\n int swapped = 0;\n for (int j = 0; j < n - 1 - i; j++)\n  if (a[j] > a[j+1]) { int t = a[j]; a[j] = a[j+1]; a[j+1] = t; swapped = 1; }\n if (!swapped) break;\n}\nfor (int i = 0; i < n; i++) printf("%d ", a[i]);',
        "swaps equal values": SORT.replace("a[j] > a[j + 1]", "a[j] >= a[j + 1]"),
        "selection sort": 'for (int i = 0; i < n; i++)\n for (int j = i + 1; j < n; j++)\n  if (a[j] < a[i]) { int t = a[i]; a[i] = a[j]; a[j] = t; }\nfor (int i = 0; i < n; i++) printf("%d\\n", a[i]);',
        "bubbles to the left": 'for (int i = 0; i < n - 1; i++)\n for (int j = n - 1; j > i; j--)\n  if (a[j] < a[j-1]) { int t = a[j]; a[j] = a[j-1]; a[j-1] = t; }\nfor (int i = 0; i < n; i++) printf("%d ", a[i]);',
    },
}

# Code mistakes, with words that the cause must contain.
WRONG_CODE: dict[str, list[tuple[str, str]]] = {
    "linear-search": [
        (FIND.replace("i < n;", "i < n - 1;"), "stops before the final element"),
        (FIND.replace("i = 0;", "i = 1;"), "never reads the first element"),
        (FIND.replace("i < n;", "i <= n;"), "past the end"),
        (FIND.replace("        break;\n", ""), "last match instead of the first"),
        (FIND.replace("pos = i;", "pos = a[i];"), "value that was found instead of its index"),
        (FIND.replace("pos = i;", "pos = i + 1;"), "1 too high"),
        (FIND.replace("== target", "!= target"), "different decision"),
        (FIND.replace("pos = -1", "pos = 0"), "prints 0 when the target is not in the array"),
        (FIND.replace("a[i] == target", "a[i] = target"), "changes a"),
        ('for (int i = 0; i < n; i++)\n    if (a[i] == target)\n        printf("%d ", i);\n    else\n        printf("%d ", -1);', "prints -1 for every element that does not match"),
        ('for (int i = 0; i < n; i++)\n    if (a[i] == target) {\n        printf("%d ", i);\n        break;\n    }\nprintf("%d", -1);', "also prints -1 after it has found the target"),
        ('for (int i = 0; i < n; i++)\n    if (a[i] == target) {\n        printf("%d", i);\n        return 0;\n    }', "prints no number when the target is not in the array"),
        ('for (int i = 0; i < n; i++) {\n    if (a[i] == target) { printf("%d", i); return 0; }\n    else { printf("%d", -1); return 0; }\n}', "looking at only the first element"),
    ],
    "second-largest": [
        (SECOND.replace("        second = max;\n", ""), "loses the old largest value"),
        (SECOND.replace("        second = max;\n        max = a[i];", "        max = a[i];\n        second = max;"), "loses the old largest value"),
        (SECOND.replace(" && a[i] != max", ""), "counts a repeated largest value"),
        (SECOND.replace("i < n;", "i < n - 1;"), "stops before the final element"),
        (SECOND.replace("i < n;", "i <= n;"), "past the end"),
        (
            SECOND.replace("second = INT_MIN", "second = 0").replace("second == INT_MIN", "second == 0"),
            "can also be in the array",
        ),
        (SECOND.replace("second = INT_MIN", "second = 0"), "starts with a value that is not always replaced"),
        (SECOND.replace('if (second == INT_MIN) printf("%d", -1); else ', ""), "without a second value"),
        (SECOND.replace('printf("%d", second)', 'printf("%d", max)'), "largest element instead of the second"),
        (SECOND.replace("a[i] > max", "a[i] < max"), "different decision"),
    ],
    "binary-search": [
        (HALVING.replace("low <= high", "low < high"), "stops before every possible index"),
        (HALVING.replace("low = mid + 1", "low = mid"), "stops getting smaller"),
        (HALVING.replace("high = mid - 1", "high = mid"), "stops getting smaller"),
        (HALVING.replace("a[mid] < target", "a[mid] > target"), "throws away the part"),
        (HALVING.replace("low = 0", "low = 1"), "leaves out part of the array"),
        (HALVING.replace("high = n - 1", "high = n - 2"), "leaves out part of the array"),
        (HALVING.replace("high = n - 1", "high = n"), "past the end"),
        (HALVING.replace("pos = mid", "pos = a[mid]"), "value that was found instead of its index"),
        (HALVING.replace("low = mid + 1", "low = mid + 2"), "throws away the part"),
        (HALVING.replace("pos = -1", "pos = 0"), "prints 0 when the target is not in the array"),
    ],
    "bubble-sort": [
        (SORT.replace("n - i - 1", "n - i - 2"), "never compares the final element"),
        (SORT.replace("n - i - 1", "n - i"), "past the end"),
        (SORT.replace("j = 0", "j = 1"), "never compares the first element"),
        (SORT.replace("i < n - 1", "i < n - 2"), "stops sorting too early"),
        (SORT.replace("i < n - 1", "i < 1"), "stops sorting too early"),
        (SORT.replace("a[j] > a[j + 1]", "a[j] < a[j + 1]"), "largest to smallest"),
        (SORT.replace("            int temp = a[j];\n", "").replace("= temp", "= a[j]"), "loses a value"),
        (SORT.replace("i < n;", "i < n - 1;"), "fewer numbers"),
        (SORT.replace("            a[j + 1] = temp;\n", ""), "loses a value"),
    ],
}  # fmt: skip

# Mistakes in the thinking: the changed steps, words of the cause, and steps to review.
WRONG_THINKING: dict[str, list[tuple[dict, str, list[str]]]] = {
    "linear-search": [
        ({"loop_end_condition": "i < n - 1"}, "stops before the final element", ["loop_end_condition"]),
        ({"after_match": "continue"}, "last match instead of the first", ["after_match"]),
        ({"after_match": "continue", "update": "print(i)"}, "every match", ["after_match"]),
        ({"not_found": "else print(-1)"}, "prints -1 for every element", ["not_found"]),
        ({"loop_start": "i = 1"}, "never reads the first element", ["loop_start"]),
        ({"update": "print(a[i])"}, "value that was found", ["update"]),
    ],
    "second-largest": [
        ({"update": "max = a[i]"}, "loses the old largest value", ["update"]),
        ({"update": "max = a[i], second = max"}, "loses the old largest value", ["update"]),
        ({"second_comparison": "a[i] > second"}, "repeated largest value", ["second_comparison"]),
        ({"initialisation": "max = 0", "second_start": "second = 0"}, "", ["initialisation", "second_start"]),
        ({"second_start": "second = 0"}, "can also be in the array", ["second_start"]),
        ({"second_start": "second = a[0]"}, "", ["second_start"]),
    ],
    "binary-search": [
        ({"loop_end_condition": "low < high"}, "stops before every possible index", ["loop_end_condition"]),
        ({"direction_true": "low = mid"}, "stops getting smaller", ["direction_true"]),
        ({"direction_false": "high = mid"}, "stops getting smaller", ["direction_false"]),
        ({"direction": "a[mid] > target"}, "throws away the part", ["direction"]),
        ({"high_start": "high = n"}, "past the end", ["high_start"]),
    ],
    "bubble-sort": [
        ({"inner_condition": "j < n - i"}, "past the end", ["inner_condition"]),
        ({"outer_condition": "i < 1"}, "stops sorting too early", ["outer_condition"]),
        ({"update": "a[j] = a[j + 1], a[j + 1] = a[j]"}, "loses a value", ["update"]),
        ({"comparison": "a[j] < a[j + 1]"}, "largest to smallest", ["comparison"]),
        ({"inner_condition": "j < n - i - 2"}, "never compares the final element", ["inner_condition"]),
    ],
}  # fmt: skip

# The problems added later have their own file. Every test runs on all of them.
CODE |= array_cases.CODE
RIGHT |= array_cases.RIGHT
WRONG_CODE |= array_cases.WRONG_CODE
WRONG_THINKING |= array_cases.WRONG_THINKING
