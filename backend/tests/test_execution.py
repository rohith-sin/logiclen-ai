import random

import pytest
from fastapi.testclient import TestClient

from app.execution import execute, interpreter
from app.main import app

URL = "/api/v1/execute"

# The example from the brief: the loop stops one element early.
SKIPS_LAST = """int max = a[0];

for(int i = 1; i < n-1; i++)
{
    if(a[i] > max)
        max = a[i];
}

printf("%d", max);"""


def largest(start="a[0]", condition="i < n", check="a[i] > max") -> str:
    return (
        f"int max = {start};\nfor (int i = 1; {condition}; i++) {{\n"
        f"    if ({check}) {{\n        max = a[i];\n    }}\n}}\nprintf(\"%d\", max);"
    )


def run(code, a=(3, 5, 2, 9), **more):
    return execute(code, {"a": list(a), "n": len(a), **more})


def output(code, a=(3, 5, 2, 9), **more):
    result = run(code, a, **more)
    assert result.status == "completed", (result.runtime_error, result.code_errors)
    return result.output


# The problem from the brief


def test_skipped_last_element_is_preserved():
    result = run(SKIPS_LAST)
    assert (result.status, result.output) == ("completed", "5")
    read = {x.index for s in result.steps for x in s.active_indices}
    assert read == {0, 1, 2}  # a[3], which holds 9, is never looked at


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([3, 5, 2, 9], "9"),
        ([-7, -3, -9], "-3"),
        ([4, 9, 9, 4], "9"),
        ([6], "6"),
        ([2**31 - 1, -(2**31)], "2147483647"),
    ],
    ids=["mixed", "negative", "duplicates", "single", "int limits"],
)
def test_correct_solution(values, expected):
    assert output(largest(), values) == expected


@pytest.mark.parametrize(
    ("code", "values", "expected"),
    [
        (largest(start="0"), [-7, -3, -9], "0"),
        (largest(check="a[i] < max"), [3, 5, 2, 9], "2"),
        (largest(check="max = a[i]"), [3, 5, 2, 9], "9"),
        (largest(check="max = a[i]"), [9, 5, 2, 3], "3"),
        ("int max = a[0]; for (int i = 1; i < n; i++); printf(\"%d\", max);", [1, 2], "1"),
        ("int max=a[0]; if (a[1]>max); max=a[1]; printf(\"%d\",max);", [5, 1], "1"),
    ],
    ids=["starts at 0", "wrong operator", "= in if", "= in if, other order", "for;", "if;"],
)
def test_wrong_solutions_run_as_written(code, values, expected):
    assert output(code, values) == expected


# The trace


def test_trace_of_the_example():
    steps = run(SKIPS_LAST).steps
    assert [(s.step, s.line, s.operation, s.expression) for s in steps] == [
        (0, None, "start", None),
        (1, 1, "declare", "int max = a[0]"),
        (2, 3, "declare", "int i = 1"),
        (3, 3, "condition", "i < n - 1"),
        (4, 5, "condition", "a[i] > max"),
        (5, 6, "assign", "max = a[i]"),
        (6, 3, "assign", "i++"),
        (7, 3, "condition", "i < n - 1"),
        (8, 5, "condition", "a[i] > max"),
        (9, 3, "assign", "i++"),
        (10, 3, "condition", "i < n - 1"),
        (11, 9, "output", 'printf("%d", max)'),
    ]
    assert [s.condition.result for s in steps if s.condition] == [True, True, True, False, False]
    update = steps[5]
    assert update.variables == {"n": 4, "max": 5, "i": 1}
    assert update.arrays == {"a": [3, 5, 2, 9]}
    change = update.changes[0]
    assert (change.name, change.before, change.after) == ("max", 3, 5)
    assert [(x.array, x.index, x.access, x.value) for x in update.active_indices] == [
        ("a", 1, "read", 5)
    ]
    comparison = steps[4].condition.comparisons[0]
    assert (comparison.left, comparison.operator, comparison.right) == (5, ">", 3)
    assert [s.loops[0].iteration for s in steps if s.loops] == [1, 1, 1, 1, 2, 2, 2, 3]
    assert "i" not in steps[11].variables  # i ended with its loop
    assert (steps[11].output, steps[11].output_length) == ("5", 1)


BUBBLE = """for (int i = 0; i < n - 1; i++) {
    for (int j = 0; j < n - i - 1; j++) {
        if (a[j] > a[j + 1]) {
            int t = a[j];
            a[j] = a[j + 1];
            a[j + 1] = t;
        }
    }
}
for (int i = 0; i < n; i++) printf("%d ", a[i]);"""


@pytest.mark.parametrize("code", [SKIPS_LAST, BUBBLE, "int i = 0; while (i < n) a[i++] *= 2;"])
def test_changes_replay_forwards_and_backwards(code):
    """Applying each step's changes must lead to the next snapshot, and undoing them back."""
    steps = run(code).steps
    for old, new in zip(steps, steps[1:]):
        for start, end, side in ((old, new, "after"), (new, old, "before")):
            scalars, arrays = dict(start.variables), {k: list(v) for k, v in start.arrays.items()}
            order = new.changes if side == "after" else reversed(new.changes)
            for change in order:
                if change.index is None:
                    scalars[change.name] = getattr(change, side)
                else:
                    arrays[change.name][change.index] = getattr(change, side)
            shared = scalars.keys() & end.variables.keys()
            if new.operation == "declare":  # a new variable may reuse an ended one's name
                shared -= {change.name for change in new.changes}
            assert {k: scalars[k] for k in shared} == {k: end.variables[k] for k in shared}
            assert arrays == end.arrays


def test_execution_is_repeatable():
    assert run(BUBBLE) == run(BUBBLE)


# The engine beyond the first problem


BINARY = """int low = 0, high = n - 1, found = -1;
while (low <= high && found == -1) {
    int mid = low + (high - low) / 2;
    if (a[mid] == key) found = mid;
    else if (a[mid] < key) low = mid + 1;
    else high = mid - 1;
}
printf("%d", found);"""

LINEAR = """int found = -1;
for (int i = 0; i < n; i++) {
    if (a[i] == key) { found = i; break; }
}
printf("%d", found);"""

SECOND = """int first = INT_MIN, second = INT_MIN;
for (int i = 0; i < n; i++) {
    if (a[i] > first) { second = first; first = a[i]; }
    else if (a[i] > second && a[i] != first) second = a[i];
}
printf("%d", second);"""


def test_future_problems_match_python_on_random_inputs():
    rng = random.Random(7)
    for _ in range(60):
        a = [rng.randint(-20, 20) for _ in range(rng.randint(1, 12))]
        ordered, key = sorted(set(a)), rng.randint(-20, 20)
        assert output(largest(), a) == str(max(a))
        assert output(SKIPS_LAST, a) == str(max(a[: max(1, len(a) - 1)]))
        assert output(BUBBLE, a) == "".join(f"{x} " for x in sorted(a))
        assert output(LINEAR, a, key=key) == str(a.index(key) if key in a else -1)
        assert output(BINARY, ordered, key=key) == str(
            ordered.index(key) if key in ordered else -1
        )
        assert output(SECOND, a) == str(ordered[-2] if len(ordered) > 1 else -(2**31))


def test_largest_allowed_input_fits_the_limits():
    assert run(BUBBLE, range(30, 0, -1)).status == "completed"


# C rules


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ('printf("%d %d %d", -7 / 2, -7 % 2, 7 / -2);', "-3 -1 -3"),
        ('printf("%d", 2 + 3 * 4 - (1 - 2));', "15"),
        ('printf("%d", 10 - 4 - 3);', "3"),
        ('int x = 5; int y = x++; printf("%d %d %d", x, y, 1);', "6 5 1"),
        ('int x = 5; int y = --x; printf("%d %d", x, y);', "4 4"),
        ('int x = 1; { int x = 2; x++; } printf("%d", x);', "1"),
        ('int x = 010 + 0x1F; printf("%d", x);', "39"),
        ('int b[3] = {7}; printf("%d%d", b[0], b[2]);', "70"),
        ('int z = 0; if (z != 0 && 5 / z > 1) z = 9; printf("%d", z);', "0"),
        ('if (n > 100) printf("x"); else printf("y");', "y"),
        ('int i = 0; while (i < 5) { i++; if (i == 2) continue; printf("%d", i); }', "1345"),
        ('printf("Max: %3d|%-3d|%03d 100%%\\n", 1, 2, 3);', "Max:   1|2  |003 100%\n"),
        ('printf("%d", !0 + (1 < 2) + -(-3));', "5"),
        ('printf("a"); return; printf("b");', "a"),
        ("#include <stdio.h>\n// note\nint main() { /* x */ printf(\"%d\", n); return 0; }", "4"),
        ('printf("// not a comment");', "// not a comment"),
    ],
)
def test_c_rules(code, expected):
    assert output(code) == expected


@pytest.mark.parametrize("operator", ["+", "-", "*", "/", "%"])
def test_expression_text_keeps_its_meaning(operator):
    # The shown text drops spare brackets, so it must still give the same value.
    rng = random.Random(operator)
    for _ in range(40):
        x, y, z = (rng.randint(1, 9) for _ in range(3))
        other = rng.choice("+-*/%")
        source = f"int r = {x} {operator} ({y} {other} {z}); printf(\"%d\", r);"
        first = run(source)
        if first.status != "completed":
            continue
        shown = first.steps[1].expression
        assert output(f'{shown}; printf("%d", r);') == first.output


# Runtime errors and limits


@pytest.mark.parametrize(
    ("code", "status", "error", "line"),
    [
        (largest(condition="i <= n"), "runtime_error", "index_out_of_bounds", 3),
        ("int i = 0;\nprintf(\"%d\", a[i - 1]);", "runtime_error", "index_out_of_bounds", 2),
        ("a[n] = 1;", "runtime_error", "index_out_of_bounds", 1),
        ("int max;\nif (a[0] > max) max = 1;", "runtime_error", "uninitialised_variable", 2),
        ("int x = x + 1;", "runtime_error", "uninitialised_variable", 1),
        ("int b[3]; b[0] = 1; printf(\"%d\", b[1]);", "runtime_error", "uninitialised_variable", 1),
        ("int x = 5 / (n - 4);", "runtime_error", "division_by_zero", 1),
        ("int x = 5 % 0;", "runtime_error", "division_by_zero", 1),
        ("int x = INT_MAX;\nx++;", "runtime_error", "integer_overflow", 2),
        ("int x = INT_MIN / -1;", "runtime_error", "integer_overflow", 1),
        ("int b[n - 4];", "runtime_error", "invalid_array_size", 1),
        ("int b[1000000];", "runtime_error", "invalid_array_size", 1),
        ("while (1) { }", "limit_exceeded", "loop_limit", 1),
        ("for (;;);", "limit_exceeded", "loop_limit", 1),
        ("for (int i = 0; i < n; i--) { }", "limit_exceeded", "loop_limit", 1),
        ("for (int i=0;i<900;i++) for (int j=0;j<900;j++) { }", "limit_exceeded", "step_limit", 1),
        ("while (1) printf(\"0123456789\");", "limit_exceeded", "output_limit", 1),
    ],
)
def test_runtime_errors(code, status, error, line):
    result = run(code)
    assert (result.status, result.runtime_error.code) == (status, error)
    assert result.runtime_error.line == line
    last = result.steps[-1]
    assert (last.operation, last.error) == ("error", result.runtime_error)
    assert len(result.steps) <= interpreter.MAX_STEPS + 1


def test_invalid_index_is_in_the_trace_and_earlier_output_is_kept():
    result = run('printf("%d", a[0]); printf("%d", a[4]);')
    assert result.output == "3"
    access = result.steps[-1].active_indices[0]
    assert (access.index, access.access, access.value) == (4, "invalid", None)


# Syntax errors and unsupported code


@pytest.mark.parametrize(
    ("code", "error", "line"),
    [
        ("int x = 1\nint y = 2;", "syntax_error", 2),
        ("int x = 1;\nint y = ;\nx = 2;", "syntax_error", 2),
        ("int x = 1;\nif (x => 2) x = 1;", "syntax_error", 2),
        ("for (int i = 0, i < n, i++) { }", "syntax_error", 1),
        ("if (1) {\n int x = 1;", "syntax_error", 1),
        ("int x = 1;\n}", "syntax_error", 2),
        ("int x; /* never closed", "syntax_error", 1),
        ("", "syntax_error", None),
        ("// only a comment", "syntax_error", None),
        ("if (0)\n y = 1;", "undeclared_variable", 2),
        ("int x = 1; int x = 2;", "invalid_code", 1),
        ("int n = 4;", "input_redeclared", 1),
        ("int main() { int a[] = {1, 2}; }", "input_redeclared", 1),
        ("break;", "invalid_code", 1),
        ("5 = n;", "invalid_code", 1),
        ("n[0] = 1;", "invalid_code", 1),
        ('printf("%d");', "invalid_code", 1),
        ("printf(n);", "invalid_code", 1),
        ("int i = 0; i = i++;", "undefined_order", 1),
        ("int i = 0; a[i] = i++;", "undefined_order", 1),
        ("a[0] = a[0]++;", "undefined_order", 1),
        ('int i = 0; printf("%d %d", i, i++);', "undefined_order", 1),
        ("int main() { int x = INT_MIN; }", "undeclared_variable", 1),
        ("float x = 1;", "unsupported", 1),
        ("char c = 'a';", "unsupported", 1),
        ("int x = 1.5;", "unsupported", 1),
        ("int x = 2147483648;", "unsupported", 1),
        ("int *p;", "unsupported", 1),
        ("int x = *a;", "unsupported", 1),
        ("int b[2][2];", "unsupported", 1),
        ("struct s { int x; };", "unsupported", 1),
        ('scanf("%d", &n);', "unsupported", 1),
        ('system("dir");', "unsupported", 1),
        ("int x = abs(n);", "unsupported", 1),
        ("do { n--; } while (n > 0);", "unsupported", 1),
        ("switch (n) { case 1: break; }", "unsupported", 1),
        ("int x = n > 1 ? 1 : 2;", "unsupported", 1),
        ("int x = n & 1;", "unsupported", 1),
        ("int x = (int) n;", "unsupported", 1),
        ("int x = sizeof(a);", "unsupported", 1),
        ("again: goto again;", "unsupported", 1),
        ("#define N 5\nint x = N;", "unsupported", 1),
        ("#include <windows.h>\nint x;", "unsupported", 1),
        ("int f(int x) { return x; } int main() { }", "unsupported", 1),
        ("int g; int main() { }", "unsupported", 1),
        ("int x = " + "(" * 900 + "1" + ")" * 900 + ";", "too_complex", None),
    ],
)
def test_code_that_cannot_run(code, error, line):
    result = run(code)
    assert result.status == "code_error"
    assert (result.code_errors[0].code, result.code_errors[0].line) == (error, line)
    assert (result.steps, result.output) == ([], "")  # nothing was run


def test_every_problem_is_reported_together():
    errors = run("float x;\nint y = z;\nbreak;").code_errors
    assert [e.line for e in errors] == [1, 2, 3]


# The endpoint


def post(**body):
    return TestClient(app).post(URL, json={"problem_id": "largest-element", **body})


def test_endpoint_returns_output_and_trace():
    response = post(code=SKIPS_LAST, input={"a": [3, 5, 2, 9]})
    assert response.status_code == 200
    body = response.json()
    assert (body["status"], body["output"], len(body["steps"])) == ("completed", "5", 12)
    assert (body["code_errors"], body["runtime_error"]) == ([], None)


def test_code_mistakes_are_results_not_http_errors():
    response = post(code="int x = ;", input={"a": [1]})
    assert (response.status_code, response.json()["status"]) == (200, "code_error")


@pytest.mark.parametrize(
    ("values", "code"),
    [
        ({}, "invalid_input"),
        ({"a": []}, "invalid_input"),
        ({"a": 5}, "invalid_input"),
        ({"a": [1], "n": 9}, "invalid_input"),
        ({"a": [2**31]}, "invalid_input"),
        ({"a": [0] * 31}, "invalid_input"),
        ({"a": [1.5]}, "invalid_request"),
        ({"a": ["1"]}, "invalid_request"),
        ({"a": [True]}, "invalid_request"),
    ],
)
def test_bad_input_is_rejected(values, code):
    response = post(code="int x;", input=values)
    assert response.status_code == 422
    assert response.json().get("code") == code


def test_code_size_and_problem_are_checked():
    assert post(code="x" * 5001, input={"a": [1]}).status_code == 422
    unknown = TestClient(app).post(
        URL, json={"problem_id": "nope", "code": "int x;", "input": {"a": [1]}}
    )
    assert (unknown.status_code, unknown.json()["code"]) == (404, "unknown_problem")


def test_execution_does_not_use_sarvam():
    import subprocess
    import sys

    check = "import sys, app.execution; print([m for m in sys.modules if 'sarvam' in m])"
    done = subprocess.run([sys.executable, "-c", check], capture_output=True, text=True)
    assert done.stdout.strip() == "[]", done.stderr
