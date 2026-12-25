import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_execution import SKIPS_LAST, largest

from app.comparison import compare, replay
from app.comparison import engine as comparison_engine
from app.comparison.inputs import test_inputs as all_inputs
from app.comparison.logic import write_c, write_program
from app.comparison.reference import REFERENCES
from app.execution import execute, prepare, run, run_quickly
from app.intent import build_messages
from app.main import app
from app.problems import PROBLEMS
from app.schemas import STEP_NAMES, Ambiguity, IntendedAlgorithm, Step

PROBLEM = PROBLEMS["largest-element"]
RIGHT = REFERENCES["largest-element"]


def logic(ambiguities=(), **changes) -> IntendedAlgorithm:
    """The right logic for the largest element, with some steps changed."""
    steps = {
        name: Step(
            evidence="said" if text else None,
            status="stated" if text else "missing",
            expression=text,
        )
        for name, text in {**RIGHT, **changes}.items()
    }
    return IntendedAlgorithm(**steps, ambiguities=list(ambiguities))


def check(intended, code, **more):
    return compare(PROBLEM, intended, code, **more)


def test_reference_matches_python_on_every_test_input():
    code = write_c(RIGHT)
    inputs = list(all_inputs(PROBLEM))
    assert len(inputs) > 500
    for values in inputs[::7] + inputs[-80:]:
        assert execute(code, PROBLEM.bind(values)).printed_values == [max(values["a"])]


# Verdicts


ZERO = {"initialisation": "max = 0"}
SMALLER = {"comparison": "a[i] < max"}
TOO_FAR = {"loop_end_condition": "i <= n"}


@pytest.mark.parametrize(
    ("changes", "code", "verdict"),
    [
        ({}, largest(), "correct"),
        ({}, SKIPS_LAST, "implementation"),
        ({}, largest(check="a[i] < max"), "implementation"),
        ({}, largest(check="max = a[i]"), "implementation"),
        ({}, largest(condition="i <= n"), "implementation"),
        ({}, "int max = a[0];", "implementation"),
        ({}, "while (1) { }", "implementation"),
        (ZERO, largest(start="0"), "conceptual"),
        (SMALLER, largest(check="a[i] < max"), "conceptual"),
        (TOO_FAR, largest(condition="i <= n"), "conceptual"),
        (ZERO, SKIPS_LAST, "both"),
        (SMALLER, largest(start="0"), "both"),
        (ZERO, largest(), "explanation_differs"),
        ({"output": "print(a[0])"}, largest(), "explanation_differs"),
    ],
)
def test_verdicts(changes, code, verdict):
    report = check(logic(**changes), code)
    assert report.verdict == verdict
    kinds = {
        "correct": [],
        "implementation": ["implementation"],
        "both": ["conceptual", "implementation"],
    }.get(verdict, ["conceptual"])
    assert [f.kind for f in report.findings] == kinds


@pytest.mark.parametrize(
    "code",
    [
        'int big = INT_MIN; for (int k = 0; k < n; k++) if (a[k] >= big) big = a[k]; '
        'printf("Largest = %d\\n", big);',
        "int m = a[n-1]; for (int k = n-1; k >= 0; k--) if (m < a[k]) m = a[k]; printf(\"%d\", m);",
        "int p = 0; int i = 1; while (i < n) { if (a[i] > a[p]) p = i; i++; } "
        'printf("%d", a[p]);',
        "#include <stdio.h>\nint main() { int m = a[0]; for (int i = 0; i < n; i++) "
        '{ if (a[i] <= m) continue; m = a[i]; } printf("%d", m); return 0; }',
    ],
)
def test_different_but_correct_code_is_correct(code):
    assert check(logic(), code).verdict == "correct"


@pytest.mark.parametrize(
    "changes",
    [
        {"comparison": "max < a[i]"},
        {"comparison": "a[i] >= max", "loop_start": "i = 0"},
        {"loop_start": "i = n - 1", "loop_end_condition": "i >= 0"},
        {
            "initialisation": "max = 0",
            "comparison": "a[i] > a[max]",
            "update": "max = i",
            "output": "print(a[max])",
        },
        {"output": "return max"},
    ],
    ids=["swapped", "from 0", "backwards", "stores index", "return"],
)
def test_different_but_correct_logic_is_correct(changes):
    assert check(logic(**changes), largest()).verdict == "correct"


# Findings


def test_example_from_the_brief():
    report = check(logic(), SKIPS_LAST, test_input={"a": [3, 5, 2, 9]})
    finding = report.findings[0]
    assert finding.input == {"a": [3, 5, 2, 9]}  # the student's own input shows it
    assert (finding.expected_output, finding.intended_output, finding.code_output) == (
        "9", "9", "5",
    )  # fmt: skip
    split = finding.divergence
    assert (split.kind, split.element) == ("not_checked", 3)
    assert split.message == "Your code does not read a[3] on this input."
    code_run = report.runs.code.result
    stop = code_run.steps[split.other_at.step]
    assert (stop.expression, stop.condition.result, stop.line) == ("i < n - 1", False, 3)
    assert [r.result.output for r in (report.runs.expected, report.runs.intended)] == ["9", "9"]


@pytest.mark.parametrize(
    ("changes", "code", "values", "kind", "element"),
    [
        ({}, SKIPS_LAST, [1, 2], "not_checked", 1),
        ({}, largest(check="a[i] < max"), [1, 2], "different_answer", 1),
        ({}, largest(check="max = a[i]"), [2, 1], "different_answer", 1),
        ({}, largest(condition="i <= n"), [1], "runtime_error", None),
        ({}, "while (1) { }", [1], "never_ends", None),
        ({}, "int max = a[0];", [1], "output", None),
        (
            {},
            'int m = -1000; for (int i = 0; i < n; i++) if (a[i] > m) m = a[i]; printf("%d", m);',
            [-1001],
            "different_answer",
            0,
        ),
    ],
)
def test_simplest_counterexample_and_first_difference(changes, code, values, kind, element):
    finding = check(logic(**changes), code).findings[0]
    assert finding.input == {"a": values}
    assert (finding.divergence.kind, finding.divergence.element) == (kind, element)


def test_counterexample_really_shows_the_mistake():
    for changes, code in [({}, SKIPS_LAST), (ZERO, largest(start="0")), (SMALLER, SKIPS_LAST)]:
        for finding in check(logic(**changes), code).findings:
            pair = (
                (finding.expected_output, finding.intended_output)
                if finding.kind == "conceptual"
                else (finding.intended_output, finding.code_output)
            )
            assert pair[0] != pair[1]
            assert finding.expected_output == str(max(finding.input["a"]))


@pytest.mark.parametrize(
    ("changes", "steps"),
    [
        (ZERO, ["initialisation"]),
        (SMALLER, ["comparison"]),
        (TOO_FAR, ["loop_end_condition"]),
        ({"output": "print(a[0])"}, ["output"]),
        ({"update": "a[i] = max"}, ["update"]),
        ({**ZERO, **SMALLER}, ["initialisation", "comparison"]),
        ({**ZERO, **SMALLER, **TOO_FAR}, []),  # more than two: no simple answer to give
    ],
)
def test_steps_to_review(changes, steps):
    assert check(logic(**changes), largest()).findings[0].steps_to_review == steps


def test_a_harmless_difference_is_not_blamed():
    # Starting the loop at 0 only repeats a[0], so the comparison is the only mistake.
    report = check(logic(loop_start="i = 0", **SMALLER), largest())
    assert report.findings[0].steps_to_review == ["comparison"]


# When a comparison is not possible, nothing about the answer is revealed


def assert_reveals_nothing(report):
    assert (report.findings, report.runs, report.inputs_tested) == ([], None, 0)


def test_missing_step_asks_the_student():
    report = check(logic(comparison=None), SKIPS_LAST)
    assert report.verdict == "unclear_explanation"
    assert [(q.step, q.reason) for q in report.questions] == [("comparison", "not_specified")]
    assert_reveals_nothing(report)


def test_open_ambiguity_blocks_the_comparison():
    question = Ambiguity(step="update", reason="multiple_readings", question="Which one?")
    report = check(logic([question]), largest())
    assert (report.verdict, report.questions) == ("unclear_explanation", [question])
    assert_reveals_nothing(report)


@pytest.mark.parametrize(
    ("step", "text"),
    [
        ("output", "max"),
        ("update", "a = 1"),
        ("initialisation", "a[0] = max"),
        ("comparison", "a[i] > "),
        ("update", "max = a[i]; max = 0"),
        ("update", 'system("dir")'),
        ("comparison", "(" * 90 + "1" + ")" * 90 + " > " + "1" * 90),
    ],
)
def test_logic_that_cannot_run_is_asked_about_not_fixed(step, text):
    report = check(logic(**{step: text}), largest())
    assert report.verdict == "unclear_explanation"
    assert [(q.step, q.reason) for q in report.questions] == [(step, "cannot_run")]


def test_code_errors_are_returned_without_a_report():
    report = check(logic(), "int x = ;")
    assert (report.verdict, report.code_errors[0].code) == ("code_cannot_run", "syntax_error")
    assert_reveals_nothing(report)


# Safety and repeatability


def test_report_is_repeatable():
    assert check(logic(**ZERO), SKIPS_LAST) == check(logic(**ZERO), SKIPS_LAST)


def test_endless_code_and_logic_stop_early():
    endless = logic(update="i = 0")
    code = largest().replace("max = a[i]", "i = 0")
    report = check(endless, code)
    assert report.verdict == "conceptual"
    assert report.inputs_tested < len(list(all_inputs(PROBLEM)))


def test_normal_code_is_tried_on_every_input():
    assert check(logic(), largest()).inputs_tested == len(list(all_inputs(PROBLEM)))


def test_the_direction_of_the_loop_is_reported_as_an_assumption():
    assert check(logic(), largest()).assumptions == ["i goes up by 1 after each round."]
    down = logic(loop_start="i = n - 1", loop_end_condition="i >= 0")
    assert check(down, largest()).assumptions == ["i goes down by 1 after each round."]


def test_the_extraction_prompt_never_contains_the_reference():
    import app.intent as intent

    text = str(build_messages(PROBLEM, "my explanation")).replace(" ", "")
    assert RIGHT["comparison"].replace(" ", "") not in text
    assert "REFERENCES" not in vars(intent)
    listed = TestClient(app).get("/api/v1/problems").text
    assert RIGHT["comparison"] not in listed


def test_quick_runs_agree_with_traced_runs():
    for code in (largest(), SKIPS_LAST, largest(condition="i <= n"), "while (1) n = n;"):
        program = prepare(code, {"a": [1], "n": 1})
        for values in ([1], [2, 1], [-3, 5, 5]):
            inputs = {"a": values, "n": len(values)}
            traced, (quick, work) = run(program, inputs), run_quickly(program, inputs)
            assert quick.model_copy(update={"steps": traced.steps}) == traced
            assert work >= len(traced.steps)


def test_no_language_model_is_involved(monkeypatch):
    import app.main as main

    def refuse():
        raise AssertionError("Sarvam was called")

    monkeypatch.setattr(main, "get_client", refuse)
    assert post().status_code == 200


# The endpoint


def post(**changes):
    body = {
        "problem_id": "largest-element",
        "intended_algorithm": logic().model_dump(mode="json"),
        "confirmed": True,
        "code": SKIPS_LAST,
        **changes,
    }
    return TestClient(app).post("/api/v1/compare", json=body)


def test_endpoint():
    body = post(input={"a": [3, 5, 2, 9]}).json()
    assert body["verdict"] == "implementation"
    assert body["runs"]["input"] == {"a": [3, 5, 2, 9]}
    assert {len(body["runs"][v]["result"]["steps"]) > 5 for v in ("expected", "intended", "code")}


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"confirmed": False}, 422),
        ({"input": {"a": []}}, 422),
        ({"input": {}}, 422),
        ({"problem_id": "nope"}, 404),
    ],
)
def test_bad_requests(changes, status):
    assert post(**changes).status_code == status


def test_unconfirmed_logic_is_rejected():
    body = {"intended_algorithm": logic().model_dump(mode="json"), "code": SKIPS_LAST}
    assert TestClient(app).post("/api/v1/compare", json=body).status_code == 422


def test_steps_cover_every_part_of_the_logic():
    _, lines = write_program(RIGHT)
    assert set(RIGHT) == set(STEP_NAMES) == set(lines) == set(PROBLEM.step_names)


@pytest.mark.parametrize("name", PROBLEMS)
def test_the_saved_example_still_gives_the_example_report(name):
    """The website uses these earlier Sarvam answers when Sarvam cannot answer."""
    path = Path(__file__).resolve().parents[2] / "frontend/src/fixtures/examples.json"
    example = json.loads(path.read_text(encoding="utf-8"))[name]
    saved = IntendedAlgorithm.model_validate(example["savedLogic"])
    assert not saved.ambiguities
    report = compare(PROBLEMS[name], saved, example["code"])
    assert report.verdict == "implementation"
    assert report.intended_tally.passed == report.intended_tally.tested
    # The mistake can be seen on the problem's own example, which plays first.
    assert replay(PROBLEMS[name], saved, example["code"], PROBLEMS[name].example).splits
    # Every quote really is in the explanation.
    said = " ".join(example["explanation"].casefold().split())
    for step in saved.model_dump(exclude={"ambiguities"}).values():
        if step["evidence"]:
            assert " ".join(step["evidence"].casefold().split()).strip(" .,") in said

