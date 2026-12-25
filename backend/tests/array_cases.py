"""Solutions, mistakes and answers for the five problems added with the configured engine."""

SMALLEST = """int min = a[0];
for (int i = 1; i < n; i++) {
    if (a[i] < min)
        min = a[i];
}
printf("%d", min);"""

SUM = """int sum = 0;
for (int i = 0; i < n; i++) {
    sum = sum + a[i];
}
printf("%d", sum);"""

EVEN = """int count = 0;
for (int i = 0; i < n; i++) {
    if (a[i] % 2 == 0)
        count = count + 1;
}
printf("%d", count);"""

OCCURS = """int count = 0;
for (int i = 0; i < n; i++) {
    if (a[i] == target)
        count = count + 1;
}
printf("%d", count);"""

LAST = """int pos = -1;
for (int i = 0; i < n; i++) {
    if (a[i] == target)
        pos = i;
}
printf("%d", pos);"""

FROM_RIGHT = """int pos = -1;
for (int i = n - 1; i >= 0; i--) {
    if (a[i] == target) {
        pos = i;
        break;
    }
}
printf("%d", pos);"""

CODE = {
    "smallest-element": SMALLEST,
    "sum-of-array": SUM,
    "count-even": EVEN,
    "count-occurrences": OCCURS,
    "last-occurrence": LAST,
}


def _last(v: dict) -> list[int]:
    return [max((i for i, x in enumerate(v["a"]) if x == v["target"]), default=-1)]


TRUTH = {
    "smallest-element": lambda v: [min(v["a"])],
    "sum-of-array": lambda v: [sum(v["a"])],
    "count-even": lambda v: [sum(x % 2 == 0 for x in v["a"])],
    "count-occurrences": lambda v: [v["a"].count(v["target"])],
    "last-occurrence": _last,
}

RIGHT: dict[str, dict[str, str]] = {
    "smallest-element": {
        "from the largest int": 'int m = INT_MAX;\nfor (int i = 0; i < n; i++) if (a[i] < m) m = a[i];\nprintf("%d", m);',
        "keeps equal values": SMALLEST.replace("a[i] < min", "a[i] <= min"),
        "from the right": 'int m = a[n - 1], i = n - 2;\nwhile (i >= 0) { if (m > a[i]) m = a[i]; i--; }\nprintf("%d", m);',
        "keeps the index": 'int k = 0;\nfor (int i = 1; i < n; i++) if (a[i] < a[k]) k = i;\nprintf("%d", a[k]);',
        "sorts first": 'for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) if (a[j] < a[i]) { int t = a[i]; a[i] = a[j]; a[j] = t; }\nprintf("%d", a[0]);',
    },
    "sum-of-array": {
        "plus equals": SUM.replace("sum = sum + a[i]", "sum += a[i]"),
        "starts with the first": SUM.replace("sum = 0", "sum = a[0]").replace("i = 0", "i = 1"),
        "from the right": 'int s = 0;\nfor (int i = n - 1; i >= 0; i--) s += a[i];\nprintf("%d", s);',
        "while loop": 'int s = 0, i = 0;\nwhile (i < n) s += a[i++];\nprintf("%d", s);',
        "two totals": 'int up = 0, down = 0;\nfor (int i = 0; i < n; i++) if (a[i] > 0) up += a[i]; else down += a[i];\nprintf("%d", up + down);',
        "both ends": 'int s = 0, l = 0, r = n - 1;\nwhile (l < r) { s += a[l] + a[r]; l++; r--; }\nif (l == r) s += a[l];\nprintf("%d", s);',
        "whole program": '#include <stdio.h>\nint main() {\n    int total = 0;\n    for (int i = 0; i < n; ++i) total += a[i];\n    printf("%d\\n", total);\n    return 0;\n}',
    },
    "count-even": {
        "increment": EVEN.replace("count = count + 1", "count++"),
        "not odd": EVEN.replace("a[i] % 2 == 0", "!(a[i] % 2)"),
        "takes away the odd ones": 'int c = n;\nfor (int i = 0; i < n; i++) if (a[i] % 2 != 0) c--;\nprintf("%d", c);',
        "by halves": EVEN.replace("a[i] % 2 == 0", "a[i] / 2 * 2 == a[i]"),
        "adds the comparison": EVEN.replace("    if (a[i] % 2 == 0)\n        count = count + 1;", "    count += a[i] % 2 == 0;"),
        "skips the odd ones": 'int c = 0;\nfor (int i = 0; i < n; i++) {\n if (a[i] % 2) continue;\n c++;\n}\nprintf("%d", c);',
    },
    "count-occurrences": {
        "increment": OCCURS.replace("count = count + 1", "count++"),
        "other side": OCCURS.replace("a[i] == target", "target == a[i]"),
        "difference": OCCURS.replace("a[i] == target", "a[i] >= target && a[i] <= target"),
        "takes away the others": 'int c = n;\nfor (int i = 0; i < n; i++) if (a[i] != target) c--;\nprintf("%d", c);',
        "from the right": 'int c = 0;\nfor (int i = n; i > 0; i--) if (a[i - 1] == target) c++;\nprintf("%d", c);',
    },
    "last-occurrence": {
        "from the right": FROM_RIGHT,
        "print and return": 'for (int i = n - 1; i >= 0; i--)\n if (a[i] == target) { printf("%d", i); return 0; }\nprintf("%d", -1);',
        "while loop": 'int i = n - 1;\nwhile (i >= 0 && a[i] != target) i--;\nprintf("%d", i);',
        "minus one as text": LAST.replace('printf("%d", pos);', 'if (pos == -1) printf("-1"); else printf("%d", pos);'),
    },
}  # fmt: skip


def _changed(code: str, *cases: tuple[str, str, str]) -> list[tuple[str, str]]:
    """(the solution with one part replaced, words of the cause)"""
    for old, _, _ in cases:
        assert old in code, old
    return [(code.replace(old, new, 1), cause) for old, new, cause in cases]


# Common beginner mistakes. The cause must be the real reason, not only a wrong verdict.
WRONG_CODE: dict[str, list[tuple[str, str]]] = {
    "smallest-element": _changed(
        SMALLEST,
        ("i < n;", "i < n - 1;", "stops before the final element"),
        ("a[i] < min", "a[i] > min", "prints the largest element"),
        ("i < n;", "i <= n;", "past the end"),
        ("int min = a[0];\nfor (int i = 1", "int min = 0;\nfor (int i = 0", "may not be in the array"),
        ("i = 1", "i = 2", "skips the second element"),
        ("min = a[i];", "min = i;", "wrong value in min"),
        ("    if (a[i] < min)\n", "", "prints the last element"),
        ("a[i] < min", "min = a[i]", "inside a condition instead of comparing"),
        ("int min = a[0]", "int min", "uses min before giving it a value"),
        ("min = a[i];", '{ min = a[i]; printf("%d ", min); }', "prints inside the loop"),
        ("min = a[i];", "{ min = a[i]; break; }", "leaves the loop before every element"),
        ("i++", "i += 2", "2 places at a time"),
        ('"%d", min', '"%d", a[0]', "prints the first element"),
        ("a[i] < min", "a[i] < a[i - 1]", "different decision"),
        ('printf("%d", min);', "", "never prints an answer"),
        ("i++", "", "did not end"),
    ),
    "sum-of-array": _changed(
        SUM,
        ("i = 0", "i = 1", "never reads the first element"),
        ("sum + a[i]", "a[i]", "prints only the last element"),
        ("sum = 0", "sum = 1", "starts sum at 1, so every result is 1 too high"),
        ("sum = 0", "sum = a[0]", "counts the first element twice"),
        ("sum + a[i]", "sum + i", "adds up the indexes"),
        ("sum = sum + a[i]", "sum + a[i]", "does not store it"),
        ("sum = sum + a[i]", "sum =+ a[i]", "prints only the last element"),
        ("i < n;", "i < n - 1;", "stops before the final element"),
        ("i < n;", "i <= n;", "past the end"),
        ("int sum = 0", "int sum", "uses sum before giving it a value"),
        ("    sum = sum + a[i];", '    sum = sum + a[i];\n    printf("%d ", sum);', "prints inside the loop"),
        ("    sum =", "    if (a[i] > 0) sum =", "only the elements above 0"),
        ("+ a[i];", "+ a[i]; break;", "leaves the loop before every element"),
        ('"%d", sum', '"%d", sum / n', "average instead of the total"),
        ("sum + a[i]", "sum + 1", "number of elements instead of their total"),
        ("sum + a[i]", "sum * a[i]", "prints 0"),
        ("    sum =", "    sum = 0;\n    sum =", "sets sum back to 0 inside the loop"),
        ("i++", "i += 2", "2 places at a time"),
        ("i++", "", "did not end"),
    ),
    "count-even": _changed(
        EVEN,
        ("== 0", "== 1", "counts only the odd elements above 0"),
        ("== 0", "!= 0", "counts the odd elements instead"),
        ("i < n;", "i < n - 1;", "stops before the final element"),
        ("a[i] % 2 == 0", "a[i] / 2 == 0", "different decision"),
        ("a[i] % 2 == 0", "i % 2 == 0", "never looks at the elements"),
        ("count = 0", "count = 1", "every result is 1 too high"),
        ("int count = 0", "int count", "uses count before giving it a value"),
        ("count + 1", "count + a[i]", "adds up the even elements instead of counting"),
        ("count = count + 1", "count + 1", "does not store it"),
        ("count = count + 1", "count =+ 1", "never counts higher than 1"),
        ("    if (a[i] % 2 == 0)\n", "", "counts every element"),
        ("i = 0", "i = 1", "never reads the first element"),
        ("i < n;", "i <= n;", "past the end"),
        ("count = count + 1;", "{ count++; break; }", "leaves the loop before every element"),
        ("count = count + 1;", 'printf("%d ", a[i]);', "prints inside the loop"),
        ("== 0", "== 0 && a[i] > 0", "only the even elements above 0"),
        ("count = count + 1;", "count++; else count = 0;", "sets count back to 0"),
        ("a[i] % 2 == 0", "a[i] = 2", "inside a condition instead of comparing"),
    ),
    "count-occurrences": _changed(
        OCCURS,
        ("count = count + 1;", "{ count++; break; }", "leaves the loop before every element"),
        ("==", "!=", "do not equal the target"),
        ("i < n;", "i < n - 1;", "stops before the final element"),
        ("a[i] == target", "a[i] = target", "inside a condition instead of comparing"),
        ("a[i] == target", "i == target", "never looks at the elements"),
        ("a[i] == target", "a[i] > target", "different decision"),
        ("count = 0", "count = 1", "every result is 1 too high"),
        ("int count = 0", "int count", "uses count before giving it a value"),
        ("count + 1", "count + a[i]", "adds up the matching elements"),
        ("count = count + 1", "count = i", "last position of the target instead of how often"),
        ("i = 0", "i = 1", "never reads the first element"),
        ("i < n;", "i <= n;", "past the end"),
        ("    if (a[i] == target)\n", "", "counts every element"),
        ("count = count + 1;", "count++; else count = 0;", "sets count back to 0"),
        ("count = count + 1;", "count = 1;", "never counts higher than 1"),
        ('printf("%d", count);', 'if (count) printf("%d", count); else printf("%d", -1);', "-1 instead of 0"),
    ),
    "last-occurrence": [
        *_changed(
            LAST,
            ("pos = i;", "{ pos = i; break; }", "first match instead of the last"),
            ("pos = i;", "pos = a[i];", "value that was found instead of its index"),
            ("i < n;", "i < n - 1;", "stops before the final element"),
            ("i = 0", "i = 1", "never reads the first element"),
            ("i < n;", "i <= n;", "past the end"),
            ("pos = i;", "pos = i + 1;", "1 too high"),
            ("==", "!=", "different decision"),
            ("pos = -1", "pos = 0", "prints 0 when the target is not in the array"),
            ("a[i] == target", "a[i] = target", "inside a condition instead of comparing"),
            ("int pos = -1", "int pos", "uses pos before giving it a value"),
            ("pos = i;", "pos = i; else pos = -1;", "only when it is the last element"),
            ("pos = i;", 'printf("%d ", i);', "more numbers"),
        ),
        *_changed(
            FROM_RIGHT,
            ("        break;\n", "", "first match instead of the last"),
            ("i = n - 1", "i = n", "past the end"),
            ("i >= 0", "i > 0", "never reads the first element"),
        ),
        (
            'for (int i = n - 1; i >= 0; i--)\n    if (a[i] == target) {\n'
            '        printf("%d", i);\n        return 0;\n    }',
            "prints no number when the target is not in the array",
        ),
    ],
}  # fmt: skip

WRONG_THINKING: dict[str, list[tuple[dict, str, list[str]]]] = {
    "smallest-element": [
        ({"initialisation": "min = 0", "loop_start": "i = 0"}, "may not be in the array", ["initialisation"]),
        ({"comparison": "a[i] > min"}, "prints the largest element", ["comparison"]),
        ({"loop_end_condition": "i < n - 1"}, "stops before the final element", ["loop_end_condition"]),
        ({"update": "min = i"}, "wrong value in min", ["update"]),
        ({"output": "print(a[0])"}, "prints the first element", ["output"]),
    ],
    "sum-of-array": [
        ({"loop_start": "i = 1"}, "never reads the first element", ["loop_start"]),
        ({"initialisation": "sum = 1"}, "every result is 1 too high", ["initialisation"]),
        ({"update": "sum = a[i]"}, "prints only the last element", ["update"]),
        ({"comparison": "a[i] > 0"}, "only the elements above 0", ["comparison"]),
        ({"update": "sum = sum + i"}, "adds up the indexes", ["update"]),
        ({"initialisation": "sum = a[0]"}, "counts the first element twice", ["initialisation"]),
    ],
    "count-even": [
        ({"comparison": "a[i] % 2 == 1"}, "counts only the odd elements above 0", ["comparison"]),
        ({"update": "count = count + a[i]"}, "adds up the even elements", ["update"]),
        ({"initialisation": "count = 1"}, "every result is 1 too high", ["initialisation"]),
        ({"loop_end_condition": "i <= n"}, "past the end", ["loop_end_condition"]),
        ({"comparison": "i % 2 == 0"}, "never looks at the elements", ["comparison"]),
    ],
    "count-occurrences": [
        ({"comparison": "a[i] != target"}, "do not equal the target", ["comparison"]),
        ({"update": "count = i"}, "last position of the target", ["update"]),
        ({"update": "count = 1"}, "never counts higher than 1", ["update"]),
        ({"loop_start": "i = 1"}, "never reads the first element", ["loop_start"]),
    ],
    "last-occurrence": [
        ({"after_match": "stop"}, "first match instead of the last", ["after_match"]),
        ({"update": "pos = a[i]"}, "value that was found", ["update"]),
        ({"loop_end_condition": "i < n - 1"}, "stops before the final element", ["loop_end_condition"]),
        ({"not_found": "print(0)"}, "prints 0 when the target is not in the array", ["not_found"]),
        ({"loop_start": "i = n - 1", "loop_end_condition": "i >= 0", "comparison": "a[i] == target"},
         "first match instead of the last", ["loop_start", "loop_end_condition"]),
    ],
}  # fmt: skip
