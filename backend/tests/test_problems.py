"""Linear search, second-largest distinct element, binary search and bubble sort."""

import json
import re

import pytest
from conftest import FakeSarvam
from fastapi.testclient import TestClient
import array_cases
from problem_cases import CODE, RIGHT, WRONG_CODE, WRONG_THINKING, logic, problem

from app import intent_steps
from app.comparison import compare, replay
from app.comparison.inputs import test_inputs as all_inputs
from app.comparison.logic import write_c, write_program
from app.comparison.reference import REFERENCES
from app.execution import execute, prepare, run_quickly
from app.intent import IntentExtractor, build_messages, is_valid_step
from app.main import app
from app.misconceptions import IDEAS
from app.problems import PROBLEMS

NEW = list(CODE)
TRUTH = {
    "largest-element": lambda v: [max(v["a"])],
    "linear-search": lambda v: [v["a"].index(v["target"]) if v["target"] in v["a"] else -1],
    "binary-search": lambda v: [v["a"].index(v["target"]) if v["target"] in v["a"] else -1],
    "second-largest": lambda v: [sorted(set(v["a"]))[-2] if len(set(v["a"])) > 1 else -1],
    "bubble-sort": lambda v: sorted(v["a"]),
}
TRUTH |= array_cases.TRUTH


def each(cases):
    return [
        pytest.param(name, *case, id=f"{name}-{number}")
        for name, group in cases.items()
        for number, case in enumerate(group)
    ]


# The catalogue


@pytest.mark.parametrize("name", PROBLEMS)
def test_every_problem_is_complete(name):
    p = problem(name)
    assert p.statement and p.constraints and p.topics and p.difficulty
    assert set(REFERENCES[name]) == {s.name for s in p.steps if not s.optional}
    assert all(s.label and s.question.endswith("?") and s.note for s in p.steps)
    for values, output in [(p.example, p.example_output), *((e.input, e.output) for e in p.more_examples)]:
        assert " ".join(map(str, TRUTH[name](p.bind(values) and values))) == output


@pytest.mark.parametrize("name", PROBLEMS)
def test_reference_is_right_on_every_input_and_fits_the_limits(name):
    p = problem(name)
    program = prepare(write_c(REFERENCES[name], p.shape), p.bind(p.example))
    count = 0
    for values in all_inputs(p):
        result, _ = run_quickly(program, p.bind(values))
        assert (result.status, result.printed_values) == ("completed", TRUTH[name](values)), values
        count += 1
    assert count > 100


@pytest.mark.parametrize("name", NEW)
def test_nothing_sent_out_contains_the_answer(name):
    """Neither the prompt nor the browser may see the reference."""
    p = problem(name)
    squeeze = lambda text: re.sub(r"\s", "", text)  # noqa: E731
    prompt = squeeze(str(build_messages(p, "my explanation")))
    listed = squeeze(TestClient(app).get("/api/v1/problems").text)
    for step in ("comparison", "update", "second_comparison", "direction", "direction_true",
                 "direction_false", "middle", "inner_condition", "outer_condition"):  # fmt: skip
        if answer := REFERENCES[name].get(step):
            if (name, step) == ("bubble-sort", "update"):
                continue  # how to write a swap, which says nothing about when to do it
            assert squeeze(answer) not in prompt, step
            assert squeeze(answer) not in listed, step
    assert "note" not in TestClient(app).get("/api/v1/problems").json()[1]["steps"][0]


@pytest.mark.parametrize(
    ("name", "values", "message"),
    [
        ("binary-search", {"a": [3, 1], "target": 1}, "sorted"),
        ("binary-search", {"a": [1, 1], "target": 1}, "sorted"),
        ("binary-search", {"a": [1, 2]}, "exactly these values"),
        ("linear-search", {"a": [1], "target": [1]}, "integer"),
        ("second-largest", {"a": [1001]}, "from -1000 to 1000"),
        ("bubble-sort", {"a": list(range(11))}, "1 to 10"),
    ],
)
def test_inputs_outside_the_rules_are_refused(name, values, message):
    response = TestClient(app).post(
        "/api/v1/execute", json={"problem_id": name, "code": "int x;", "input": values}
    )
    assert response.status_code == 422
    assert message in response.json()["detail"]


# Verdicts and causes


@pytest.mark.parametrize("name", NEW)
def test_right_logic_and_right_code(name):
    report = compare(problem(name), logic(name), CODE[name])
    assert (report.verdict, report.findings) == ("correct", [])
    assert "right" not in report.summary


@pytest.mark.parametrize(
    ("name", "code"),
    [pytest.param(n, c, id=f"{n}-{k}") for n, group in RIGHT.items() for k, c in group.items()],
)
def test_another_right_algorithm_is_never_a_mistake(name, code):
    p = problem(name)
    assert compare(p, logic(name), code).verdict == "correct"
    for values in [p.example, *(e.input for e in p.more_examples)]:
        assert replay(p, logic(name), code, values).splits == []


@pytest.mark.parametrize(("name", "code", "cause"), each(WRONG_CODE))
def test_mistakes_in_the_code(name, code, cause):
    p = problem(name)
    report = compare(p, logic(name), code)
    assert report.verdict == "implementation"
    (finding,) = report.findings
    why = finding.explanation
    assert cause in why.cause
    # The counterexample is real: the code really gives another result on it.
    ran = execute(code, p.bind(finding.input))
    assert ran.runtime_error or ran.printed_values != TRUTH[name](finding.input)
    if why.line:
        assert 1 <= why.line <= code.count("\n") + 1
    # The visualiser gives the same cause, on a frame that exists.
    player = replay(p, logic(name), code, finding.input)
    assert [s.cause for s in player.splits] == [why.cause]
    assert 0 < player.splits[0].frame < len(player.frames)


@pytest.mark.parametrize(("name", "changes", "cause", "review"), each(WRONG_THINKING))
def test_mistakes_in_the_thinking(name, changes, cause, review):
    p = problem(name)
    thinking = logic(name, **changes)
    report = compare(p, thinking, CODE[name])
    assert report.verdict == "explanation_differs"
    assert cause in report.findings[0].explanation.cause
    assert report.findings[0].steps_to_review == review
    # Code that follows the wrong idea faithfully is a conceptual mistake only.
    followed = compare(p, thinking, write_c({**REFERENCES[name], **changes}, p.shape))
    assert followed.verdict == "conceptual"
    assert [f.kind for f in followed.findings] == ["conceptual"]


@pytest.mark.parametrize("name", NEW)
def test_both_kinds_of_mistake_are_told_apart(name):
    changes, _, _ = WRONG_THINKING[name][0]
    code, _ = WRONG_CODE[name][2]
    report = compare(problem(name), logic(name, **changes), code)
    assert report.verdict == "both"
    assert [f.kind for f in report.findings] == ["conceptual", "implementation"]


@pytest.mark.parametrize("name", NEW)
def test_the_first_mistake_is_shown_on_a_very_small_input(name):
    for code, _ in WRONG_CODE[name]:
        (finding,) = compare(problem(name), logic(name), code).findings
        assert len(finding.input["a"]) <= 3


@pytest.mark.parametrize("name", NEW)
def test_missing_steps_are_asked_about_and_nothing_is_revealed(name):
    p = problem(name)
    for spec in p.steps:
        report = compare(p, logic(name, **{spec.name: None}), CODE[name])
        if spec.optional:
            assert report.verdict == "correct"
            continue
        assert report.verdict == "unclear_explanation"
        assert [(q.step, q.question) for q in report.questions] == [(spec.name, spec.question)]
        assert report.findings == [] and report.runs is None


def test_the_same_request_gives_the_same_report():
    for name in NEW:
        code, _ = WRONG_CODE[name][0]
        first = compare(problem(name), logic(name), code)
        assert first == compare(problem(name), logic(name), code)


def test_a_sort_in_the_wrong_order_blames_the_comparison():
    code = CODE["bubble-sort"].replace("a[j] > a[j + 1]", "a[j] < a[j + 1]").replace("a[j] > a[j+1]", "a[j] < a[j+1]")
    why = compare(problem("bubble-sort"), logic("bubble-sort"), code).findings[0].explanation
    assert (why.expression, why.area) == ("a[j] < a[j + 1]", "comparison")


# Rules of single problems


def test_duplicates_in_linear_search_need_the_first_index():
    values = {"a": [7, 3, 9, 3], "target": 3}
    p = problem("linear-search")
    last = WRONG_CODE["linear-search"][3][0]
    report = compare(p, logic("linear-search"), last, values)
    assert report.findings[0].input == values
    assert (report.findings[0].expected_output, report.findings[0].code_output) == ("1", "3")


def test_the_print_that_is_wrong_is_blamed():
    code = (
        "for (int i = 0; i < n; i++)\n  if (a[i] == target)\n    printf(\"%d \", i);\n"
        "  else\n    printf(\"%d \", -1);"
    )
    report = compare(problem("linear-search"), logic("linear-search"), code)
    assert report.findings[0].explanation.line == 5


def test_no_second_value_is_minus_one():
    p = problem("second-largest")
    for a in ([5], [5, 5, 5], [-1000]):
        assert execute(CODE["second-largest"], p.bind({"a": a})).printed_values == [-1]
    # -1 can also be a real second value.
    assert execute(CODE["second-largest"], p.bind({"a": [-1, 4]})).printed_values == [-1]


@pytest.mark.parametrize("name", ["linear-search", "second-largest", "binary-search"])
def test_a_number_written_as_text_is_an_answer(name):
    """printf("-1") is ordinary C, so it must not be reported as a mistake."""
    old = {"second-largest": 'printf("%d", -1)'}.get(name, 'printf("%d", pos)')
    new = {"second-largest": 'printf("-1\\n")'}.get(
        name, 'if (pos == -1) printf("-1\\n"); else printf("%d", pos)'
    )
    code = CODE[name].replace(old, new)
    assert code != CODE[name]
    assert compare(problem(name), logic(name), code).verdict == "correct"


def test_text_around_a_number_is_not_an_answer():
    p = problem("linear-search")
    values = p.bind({"a": [5], "target": 1})
    for text in ("Not found", "Not found in 10 elements", "1 2", "99999999999", "-"):
        assert execute(f'printf("{text}");', values).printed_values == [], text
    assert execute('printf(" -1 \\n"); printf("100%%");', values).printed_values == [-1]


def test_stopping_early_is_a_right_way_to_sort():
    source = write_c({**REFERENCES["bubble-sort"], "early_stop": "stop"}, "sort")
    p = problem("bubble-sort")
    report = compare(p, logic("bubble-sort", early_stop="stop"), CODE["bubble-sort"])
    assert report.verdict == "correct"
    result = execute(source, p.bind({"a": [1, 2, 3, 4]}))
    assert result.printed_values == [1, 2, 3, 4]
    assert max(s.loops[0].iteration for s in result.steps if s.operation == "break") == 1


def test_sort_playback_shows_states_in_between_and_one_print_part():
    p = problem("bubble-sort")
    player = replay(p, logic("bubble-sort"), CODE["bubble-sort"], p.example)
    steps = player.runs["code"].result.steps
    states = {tuple(steps[f.steps["code"]].arrays["a"]) for f in player.frames}
    assert (5, 1, 4, 2) in states and (1, 2, 4, 5) in states and len(states) > 3
    rounds = [f.round for f in player.frames if f.round is not None]
    assert rounds == sorted(rounds) and max(rounds) <= 4


def test_binary_search_playback_knows_the_range():
    p = problem("binary-search")
    other = RIGHT["binary-search"]["open end"]
    player = replay(p, logic("binary-search"), other, p.example)
    assert player.runs["expected"].range == ["low", "high"]
    assert player.runs["code"].range == ["l", "h"]
    assert "m" in player.runs["code"].pointers


@pytest.mark.parametrize("name", NEW)
def test_every_playback_frame_points_at_real_steps(name):
    p = problem(name)
    for code in [CODE[name], *(c for c, _ in WRONG_CODE[name]), *RIGHT[name].values()]:
        player = replay(p, logic(name), code, p.example)
        for frame in player.frames:
            for version, step in frame.steps.items():
                assert 0 <= step < len(player.runs[version].result.steps)
        last = player.frames[-1].steps
        assert all(last[v] == len(r.result.steps) - 1 for v, r in player.runs.items())


# Writing the logic as C


def test_the_written_order_of_two_changes_is_kept():
    source, lines = write_program(
        {**REFERENCES["second-largest"], "update": "max = a[i], second = max"}, "two_best"
    )
    assert source.index("max = a[i];") < source.index("second = max;")
    assert set(lines) == set(REFERENCES["second-largest"])


@pytest.mark.parametrize(
    ("name", "step", "text", "valid"),
    [
        ("linear-search", "after_match", "stop", True),
        ("linear-search", "after_match", "maybe", False),
        ("linear-search", "not_found", "else print(-1)", True),
        ("linear-search", "comparison", "a[i], target", False),
        ("second-largest", "update", "second = max, max = a[i]", True),
        ("second-largest", "second_start", "second = INT_MIN", True),
        ("bubble-sort", "update", "swap(a[j], a[j+1])", True),
        ("bubble-sort", "comparison", "swap(a[j], a[j+1])", False),
        ("binary-search", "middle", "mid = system(low)", False),
        ("largest-element", "update", "max = a[i], i = 1", False),
    ],
)
def test_only_the_small_language_is_accepted(name, step, text, valid):
    assert is_valid_step(problem(name), step, text) is valid


# Reading explanations, with a stand-in for Sarvam 105B


def found(evidence, expression, words="", status="stated"):
    step = {"evidence": evidence, "status": status, "expression": expression}
    return {**step, "deciding_words": words} if words != "" else step


GONE = {"evidence": None, "status": "missing", "expression": None}
SAID = (
    "I visit every element. If a[i] is equal to target I print i and stop there. "
    "After the loop I print -1."
)


def linear(**changes):
    return {
        "loop_start": found("visit every element", "i = 0", status="implied"),
        "loop_end_condition": found("visit every element", "i < n", "every element", "implied"),
        "comparison": found("a[i] is equal to target", "a[i] == target", "equal"),
        "update": found("I print i", "print(i)"),
        "after_match": found("stop there", "stop"),
        "not_found": found("After the loop I print -1", "print(-1)"),
        "alternative_readings": [],
        **changes,
    }


def read(*answers, name="linear-search", text=SAID):
    fake = FakeSarvam(*answers)
    result = IntentExtractor(fake, "sarvam-105b").extract(problem(name), text)
    return result.intended_algorithm, fake


def test_a_complete_explanation_has_no_questions():
    logic_read, fake = read(linear())
    assert logic_read.ambiguities == []
    assert compare(problem("linear-search"), logic_read, CODE["linear-search"]).verdict == "correct"
    schema = fake.calls[0]["response_format"]["json_schema"]["schema"]
    assert set(schema["properties"]) == {*problem("linear-search").step_names, "alternative_readings"}


def test_an_operator_without_words_for_it_is_not_believed():
    guess = linear(comparison=found("every element", "a[i] == target", None))
    logic_read, fake = read(guess, guess, guess)
    assert len(fake.calls) == 3
    assert [q.step for q in logic_read.ambiguities] == ["comparison"]
    invented = linear(comparison=found("every element", "a[i] == target", "matches exactly"))
    assert [q.step for q in read(invented)[0].ambiguities] == ["comparison"]


def test_words_that_were_never_said_are_asked_about():
    logic_read, _ = read(linear(not_found=found("return minus one at the end", "print(-1)")))
    assert [(q.step, q.reason) for q in logic_read.ambiguities] == [("not_found", "unverified_quote")]


@pytest.mark.parametrize("name", ["linear-search", "binary-search"])
def test_printing_a_variable_does_not_say_what_it_holds(name):
    spec = problem(name)
    assert intent_steps._only_a_name(spec, "not_found", "print(pos)")
    for said in ("print(-1)", "print(n)", "print(target)", "pos = -1", "else print(-1)"):
        assert not intent_steps._only_a_name(spec, "not_found", said)


def test_words_under_the_wrong_step_are_moved_and_not_changed():
    text = "Pos starts at zero. I visit every element. If it is equal to target, pos is i. I stop there."
    mixed = linear(
        loop_start=found("Pos starts at zero", "pos = 0"),
        loop_end_condition=found("visit every element", "i = 0, i < n", "every element"),
        comparison=found("it is equal to target", "a[i] == target", "equal"),
        update=found("pos is i", "pos = i"),
        not_found=GONE,
    )
    logic_read, fake = read(mixed, text=text)
    assert (len(fake.calls), logic_read.ambiguities) == (1, [])
    assert (logic_read.not_found.evidence, logic_read.not_found.expression) == ("Pos starts at zero", "pos = 0")
    assert (logic_read.loop_start.expression, logic_read.loop_end_condition.expression) == ("i = 0", "i < n")
    # Without words about the value, it stays a question.
    silent = {**mixed, "loop_start": GONE}
    logic_read, _ = read(silent, text=text)
    assert [q.step for q in logic_read.ambiguities] == ["not_found"]


def test_a_vague_answer_is_asked_again_and_then_becomes_a_question():
    text = "Pos starts at minus one. " + SAID.replace("print -1", "print pos")
    vague = linear(not_found=found("After the loop I print pos", "print(pos)"))
    clear = linear(not_found=found("Pos starts at minus one", "pos = -1"))
    logic_read, fake = read(vague, clear, text=text)
    assert (len(fake.calls), logic_read.not_found.expression) == (2, "pos = -1")
    logic_read, fake = read(vague, vague, vague, text=text)
    assert [q.step for q in logic_read.ambiguities] == ["not_found"]
    assert logic_read.not_found.expression is None


def test_two_meanings_become_a_question():
    logic_read, _ = read(
        linear(alternative_readings=[{"step": "not_found", "readings": ["else print(-1)", "print(-1)"]}])
    )
    (question,) = logic_read.ambiguities
    assert (question.reason, question.readings) == ("multiple_readings", ["else print(-1)", "print(-1)"])


def test_one_unusable_step_becomes_a_question_after_three_tries():
    bad = linear(update=found("I print i", "printf(i)"))
    logic_read, fake = read(bad, bad, bad)
    assert len(fake.calls) == 3
    assert [q.step for q in logic_read.ambiguities] == ["update"]


def test_a_start_about_another_variable_is_not_a_loop_start():
    logic_read, _ = read(linear(loop_start=found("visit every element", "pos = -1")))
    assert [q.step for q in logic_read.ambiguities] == ["loop_start"]


def test_two_starts_in_one_sentence():
    text = "max and second both start at 0"
    steps = {
        s.name: found(text, "max = 0, second = 0") if s.name == "initialisation"
        else {**GONE, "deciding_words": None} if s.kind == "condition" else GONE
        for s in problem("second-largest").steps
    }  # fmt: skip
    logic_read, _ = read({**steps, "alternative_readings": []}, name="second-largest", text=text)
    assert logic_read.initialisation.expression == "max = 0"
    assert logic_read.second_start.expression == "second = 0"


def test_an_optional_step_is_kept_but_never_asked_about():
    text = "nothing useful here"
    steps = {
        s.name: {**GONE, "deciding_words": None} if s.kind == "condition" else GONE
        for s in problem("bubble-sort").steps
    }
    logic_read, _ = read({**steps, "alternative_readings": []}, name="bubble-sort", text=text)
    assert "early_stop" not in [q.step for q in logic_read.ambiguities]
    assert len(logic_read.ambiguities) == len(problem("bubble-sort").steps) - 1


def test_only_the_problems_own_steps_are_sent():
    sent = json.loads(logic("bubble-sort").model_dump_json())
    assert set(sent) == {*REFERENCES["bubble-sort"], "ambiguities"}


# Wrong ideas


@pytest.mark.parametrize("name", PROBLEMS)
def test_every_problem_has_its_own_ideas(name):
    shape = problem(name).shape
    ideas = [idea for idea, about in IDEAS.items() if shape in about.shapes]
    assert "slip" in ideas and len(ideas) >= 6
    assert ("one_round" in ideas) is (name == "bubble-sort")
