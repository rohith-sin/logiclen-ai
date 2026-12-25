"""What the report says must be true of the recorded runs."""

import random
import re

import pytest
from test_comparison import PROBLEM, SMALLER, TOO_FAR, ZERO, check, logic
from test_execution import SKIPS_LAST, largest

from app.execution import execute


def loop(header, body="if (a[i] > max) max = a[i];", end='printf("%d", max);'):
    return f"int max = a[0];\nfor ({header})\n    {body}\n{end}"


@pytest.mark.parametrize(
    ("code", "cause", "example", "expression"),
    [
        (
            SKIPS_LAST,
            "Your loop stops before the final element.",
            "On input [1, 2], index 1 is skipped because i < n - 1 is 1 < 1, which is false.",
            "i < n - 1",
        ),
        (
            largest(condition="i < n-2"),
            "Your loop stops before the last 2 elements.",
            "On input [1, 2], index 1 is skipped because i < n - 2 is 1 < 0, which is false.",
            "i < n - 2",
        ),
        (
            loop("int i = 2; i < n; i++"),
            "Your code skips the second element.",
            "On input [1, 2], the loop starts at index 2, so index 1 is never read.",
            "int i = 2",
        ),
        (
            loop("int i = 1; i < n; i += 2"),
            "Your code moves 2 places at a time, so it skips elements.",
            "On input [1, 2, 3], i goes from 1 to 3, so index 2 is never read.",
            "i += 2",
        ),
        (
            loop("int i = 1; i < n; i++", "if (a[i] > max) { max = a[i]; break; }"),
            "Your code leaves the loop before every element is read.",
            "On input [1, 2, 3], break ends the loop, so index 2 is skipped.",
            "break",
        ),
        (
            largest(check="a[i] < max"),
            "Your code prints the smallest element on every tested input.",
            "On input [1, 2], at index 1, a[i] < max is 2 < 1, which is false, so max stays 1. "
            "Your logic has 2 here.",
            "a[i] < max",
        ),
        (
            loop("int i = 1; i < n; i++", "max = a[i];"),
            "Your code prints the last element on every tested input.",
            "On input [2, 1], at index 1, max = a[i] sets max to 1. Your logic has 2 here.",
            "max = a[i]",
        ),
        (
            loop("int i = 1; i < n; i++", "if (a[i] > max) max = i;"),
            "Your code stores the wrong value in max.",
            "On input [1, 2], at index 1, max = i sets max to 1. Your logic has 2 here.",
            "max = i",
        ),
        (
            largest(check="max = a[i]"),
            "Your code changes max inside a condition instead of comparing.",
            "On input [2, 1], at index 1, max = a[i] sets max to 1. Your logic has 2 here.",
            "max = a[i]",
        ),
        (
            largest(condition="i <= n"),
            "Your code reads past the end of the array.",
            "On input [1], i <= n is 1 <= 1, which is true, so the loop goes on and reads "
            "index 1. The only index is 0.",
            "i <= n",
        ),
        (
            loop("int i = 1; i < n; i++", '{ if (a[i] > max) max = a[i]; printf("%d", max); }', ""),
            "Your code prints inside the loop.",
            "On input [1], that line is never reached, so no number is printed.",
            'printf("%d", max)',
        ),
        ("int max = a[0];", "Your code never prints an answer.", None, None),
        ("while (1) { }", "Your code has a loop that did not end.", None, "1"),
    ],
)
def test_causes_of_code_mistakes(code, cause, example, expression):
    report = check(logic(), code)
    (finding,) = report.findings
    assert finding.explanation.cause == cause
    assert example is None or finding.explanation.example == example
    assert finding.explanation.expression == expression


@pytest.mark.parametrize(
    ("changes", "cause"),
    [
        (ZERO, "Your logic never reads the first element."),
        (SMALLER, "Your logic prints the smallest element on every tested input."),
        (TOO_FAR, "Your logic reads past the end of the array."),
        ({"loop_end_condition": "i < n - 1"}, "The loop in your logic stops before the final element."),
        ({"output": "print(a[0])"}, "Your logic prints the first element on every tested input."),
    ],
)
def test_causes_of_wrong_logic(changes, cause):
    assert check(logic(**changes), largest()).findings[0].explanation.cause == cause


def test_a_cause_seen_on_one_input_only_is_not_made_general():
    # It stops early only on arrays that start with 1.
    code = loop("int i = 1; i < n - (a[0] == 1); i++")
    explanation = check(logic(), code).findings[0].explanation
    assert explanation.cause == "Your code stops its loop too early on this input."


def test_scope_names_the_inputs_only_when_it_is_exact():
    scope = check(logic(), SKIPS_LAST).findings[0].explanation.scope
    assert scope == (
        "Your code and your logic differed on 141 of the 568 tested inputs: exactly those where the last "
        "element is larger than all the others."
    )
    code = loop("int i = 1; i < n - 2; i++")
    assert "exactly" not in check(logic(), code).findings[0].explanation.scope


def test_summaries_say_what_was_tested():
    passed = check(logic(), largest())
    assert passed.summary == (
        f"Your intended logic and your code both passed all {passed.inputs_tested} tested inputs."
    )
    report = check(logic(), SKIPS_LAST)
    assert report.summary == (
        "Your intended logic passed all 568 tested inputs, but your code failed 141 of them."
    )
    assert (report.intended_tally.passed, report.code_tally.passed) == (568, 427)
    for changes, code in [({}, largest()), ({}, SKIPS_LAST), (ZERO, SKIPS_LAST), (ZERO, largest())]:
        assert not re.search(r"\b(right|correct)\b", check(logic(**changes), code).summary)


def test_endless_code_reports_only_the_inputs_it_ran_on():
    report = check(logic(), "while (1) { }")
    assert report.intended_tally.tested == 568
    assert report.code_tally.tested < 100
    assert f"failed {report.code_tally.tested} of the {report.code_tally.tested}" in report.summary


def test_two_mistakes_are_shown_on_inputs_that_separate_them():
    thinking, code = check(logic(**ZERO), SKIPS_LAST).findings
    assert thinking.expected_output != thinking.intended_output
    # The student's logic works on this input, so only the code can be to blame.
    assert code.expected_output == code.intended_output != code.code_output
    assert code.explanation.cause == "Your loop stops before the final element."


def test_claims_hold_for_random_code():
    rng = random.Random(5)
    seen = set()
    for _ in range(60):
        code = (
            f"int max = {rng.choice(['a[0]', '0', 'a[n-1]', '-100', '1'])};\n"
            f"for (int i = {rng.choice('0123')}; i {rng.choice(['<', '<='])} "
            f"n{rng.choice(['', '-1', '-2', '-3'])}; {rng.choice(['i++', 'i++', 'i += 2'])}) {{\n"
            f"  if (a[i] {rng.choice(['>', '>', '>=', '<', '==', '!='])} max)\n"
            f"    max = {rng.choice(['a[i]', 'a[i]', 'i', 'a[i] + 1'])};\n"
            f"  {rng.choice(['', '', 'if (max > 2) break;'])}\n}}\n"
            'printf("%d", max);'
        )
        for finding in check(logic(), code).findings:
            says, array = finding.explanation, finding.input["a"]
            seen.add(says.cause)
            result = execute(code, PROBLEM.bind(finding.input))
            read = {x.index for s in result.steps for x in s.active_indices if x.access == "read"}
            if gone := re.search(r"index (\d+) is (?:skipped|never read)", says.example):
                assert int(gone[1]) not in read, code
            if "stops before the final element" in says.cause:
                for size in range(2, 9):
                    longer = execute(code, PROBLEM.bind({"a": list(range(size, 0, -1))}))
                    used = {x.index for s in longer.steps for x in s.active_indices}
                    assert size - 1 not in used and size - 2 in used, code
            for left, op, right, truth in re.findall(
                r"is (-?\d+) (<=|>=|==|!=|<|>) (-?\d+), which is (true|false)", says.example
            ):
                assert eval(f"{left} {op} {right}") is (truth == "true")
            assert f"[{', '.join(map(str, array))}]" in says.example
            if says.line:
                assert says.expression in {s.expression for s in result.steps if s.line == says.line}
    assert len(seen) > 8


@pytest.mark.parametrize(
    ("changes", "code", "area"),
    [
        ({}, SKIPS_LAST, "loop"),
        ({}, largest(condition="i <= n"), "loop"),
        ({}, loop("int i = 2; i < n; i++"), "loop"),
        ({}, loop("int i = 1; i < n; i += 2"), "loop"),
        ({}, loop("int i = 1; i < n; i++", "if (a[i] > max) { max = a[i]; break; }"), "loop"),
        ({}, largest(start="0").replace("i = 1", "i = 0"), "start"),
        ({}, largest(start="0"), "loop"),  # it is the first element that is never read
        ({}, largest(check="a[i] < max"), "comparison"),
        ({}, largest(check="max = a[i]"), "comparison"),
        ({}, loop("int i = 1; i < n; i++", "if (a[i] > max) max = i;"), "update"),
        ({}, loop("int i = 1; i < n; i++", end='printf("%d", a[0]);'), "output"),
        ({**ZERO, "loop_start": "i = 0"}, None, "start"),
        (SMALLER, None, "comparison"),
        (TOO_FAR, None, "loop"),
    ],
)
def test_the_area_of_a_mistake(changes, code, area):
    report = check(logic(**changes), code or largest())
    assert report.findings[0].explanation.area == area
