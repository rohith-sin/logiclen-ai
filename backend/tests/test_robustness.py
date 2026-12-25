"""Whatever a student sends, the interpreter answers with a result and never crashes."""

import random
import string

import pytest
from c_programs import WRITTEN, generated
from fastapi.testclient import TestClient

from app.execution import execute
from app.main import app
from app.problems import PROBLEMS

PROGRAMS = [*WRITTEN.values(), *generated(40).values()]
INPUTS = PROBLEMS["largest-element"].bind({"a": [3, 5, 2, 9]})
STATUSES = {"completed", "code_error", "runtime_error", "limit_exceeded"}
PIECES = [
    "{", "}", "(", ")", "[", "]", ";", ",", "=", "==", "=<", "+", "++", "--", "*", "&", "&&", "/", "%",
    "int", "for", "while", "if", "else", "break", "continue", "return", "do", "goto", "sizeof", "switch",
    "printf", "scanf", '"%d"', '"%s"', '"', "'", "a", "n", "i", "a[i]", "a[", "0", "1", "-1", "99999999999",
    "0x", "08", "1.5", "'x'", "/*", "*/", "//", "#define X", "#include <stdio.h>", "\\", "?", ":", "@",
    "\x00", "é", "త", "\n", "\r", "\t", "struct s", "float", "void", "main()", "->", ".", "...",
]  # fmt: skip


def answer(code: str):
    result = execute(code, INPUTS)
    assert result.status in STATUSES
    if result.status == "code_error":
        assert result.code_errors and not result.steps
    return result


@pytest.mark.parametrize("seed", range(6))
def test_damaged_programs_do_not_crash(seed):
    rng = random.Random(seed)
    programs = PROGRAMS
    for _ in range(150):
        code = rng.choice(programs)
        for _ in range(rng.randint(1, 4)):
            start = rng.randrange(len(code) + 1)
            end = min(len(code), start + rng.choice([0, 0, 1, 3, 12]))
            code = code[:start] + rng.choice([*PIECES, ""]) + code[end:]
        answer(code)


@pytest.mark.parametrize("seed", range(4))
def test_random_text_does_not_crash(seed):
    rng = random.Random(seed)
    for _ in range(150):
        answer(" ".join(rng.choices(PIECES, k=rng.randint(1, 25))))
        answer("".join(rng.choices(string.printable, k=rng.randint(1, 60))))


@pytest.mark.parametrize(
    "code",
    [
        "(" * 2000,
        "{" * 2000 + "}" * 2000,
        "int x = " + "(" * 900 + "1" + ")" * 900 + ";",
        "int x = " + "-" * 1 + "(-" * 700 + "1" + ")" * 700 + ";",
        "if (n) " * 700 + "n = 1;",
        "int x = 1" + " + 1" * 1200 + ";",
        "a" + "[a" * 1000,
        "\x00" * 100,
        " \n\t" * 1000,
    ],
    ids=["open", "blocks", "brackets", "minus", "ifs", "sum", "index", "nulls", "blank"],
)
def test_extreme_code_is_answered(code):
    answer(code)


@pytest.mark.parametrize(
    ("code", "status", "error"),
    [
        ("while (1) { }", "limit_exceeded", None),
        ("for (;;) { }", "limit_exceeded", None),
        ("for (int i = 0; i < 900; i++) for (int j = 0; j < 900; j++) ;", "limit_exceeded", None),
        ("while (1) printf(\"%d\", 1);", "limit_exceeded", None),
        ("int b[1000000];", "runtime_error", None),
        ("int b[0];", "runtime_error", None),
        ("int x = -1; int b[x];", "runtime_error", None),
        ("int x = a[-1];", "runtime_error", "index_out_of_bounds"),
        ("int x = a[4];", "runtime_error", "index_out_of_bounds"),
        ("a[n] = 1;", "runtime_error", "index_out_of_bounds"),
        ("int x = 1 / 0;", "runtime_error", "division_by_zero"),
        ("int x = 1 % 0;", "runtime_error", "division_by_zero"),
    ],
)
def test_limits_and_errors_stop_a_program(code, status, error):
    result = answer(code)
    assert result.status == status
    assert result.runtime_error and result.runtime_error.message
    if error:
        assert result.runtime_error.code == error


def test_nested_loops_count_their_own_rounds():
    code = 'for (int i = 0; i < 3; i++)\n  for (int j = 0; j < 2; j++)\n    printf("%d", i * 10 + j);'
    result = answer(code)
    assert result.printed_values == [0, 1, 10, 11, 20, 21]
    prints = [s for s in result.steps if s.operation == "output"]
    assert [[loop.iteration for loop in s.loops] for s in prints] == [
        [i, j] for i in (1, 2, 3) for j in (1, 2)
    ]
    # j belongs to the inner loop only, and i to the outer one.
    assert all({"i", "j"} <= s.variables.keys() for s in prints)
    assert "j" not in result.steps[-1].variables


def test_break_leaves_only_the_inner_loop():
    code = 'for (int i = 0; i < 3; i++) { while (1) { break; } printf("%d", i); }'
    assert answer(code).printed_values == [0, 1, 2]


@pytest.mark.parametrize("body", [b"", b"{", b"[]", b"null", b'{"code": 5}', b"\xff\xfe", b'{"code": "\\ud800", "input": {"a": [1]}}'])
def test_malformed_requests_get_an_answer(body):
    client = TestClient(app, raise_server_exceptions=False)
    for path in ("execute", "compare", "replay"):
        response = client.post(f"/api/v1/{path}", content=body, headers={"Content-Type": "application/json"})
        assert response.status_code < 500, (path, body, response.text[:200])
