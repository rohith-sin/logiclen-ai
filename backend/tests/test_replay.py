"""The replay must show what really ran, lined up by meaning and not by step number."""

import json
import random
from pathlib import Path

import pytest
from array_cases import FROM_RIGHT
from fastapi.testclient import TestClient
from problem_cases import logic as problem_logic
from test_comparison import PROBLEM, SMALLER, TOO_FAR, ZERO, check, logic
from test_execution import SKIPS_LAST, largest

from app.comparison import NotReady, replay
from app.execution import execute
from app.main import app
from app.problems import PROBLEMS
from app.schemas import IntendedAlgorithm

RIGHT = largest()
BACKWARDS = """int m = a[n-1];
int k = n - 2;
while (k >= 0) {
    if (a[k] > m)
        m = a[k];
    k--;
}
printf("%d", m);"""
FROM_ZERO = """int main() {
    int best = a[0];
    for (int j = 0; j < n; ++j) {
        if (a[j] <= best) continue;
        best = a[j];
    }
    printf("%d\\n", best);
    return 0;
}"""
ENDLESS = """int max = a[0];
int i = 1;
while (i < n) {
    if (a[i] > max)
        max = a[i];
}
printf("%d", max);"""


def play(code, values, **changes):
    result = replay(PROBLEM, logic(**changes), code, {"a": values})
    assert_faithful(result, values)
    return result


def assert_faithful(result, values):
    """Playback goes forward through every recorded step, and ends where the runs ended."""
    names = ["expected", "intended", "code"]
    for before, after in zip(result.frames, result.frames[1:]):
        assert after.moved
        for name in names:
            change = after.steps[name] - before.steps[name]
            endless = result.runs[name].result.status == "limit_exceeded"
            assert change == (name in after.moved) or (endless and change > 1)
    for name in names:
        run = result.runs[name]
        assert run.result.steps[0].arrays["a"] == values
        assert result.frames[-1].steps[name] == len(run.result.steps) - 1
        # The traces come from the same interpreter as the Run button.
        inputs = PROBLEM.bind({"a": values})
        assert run.result == execute(run.source, inputs)
        for frame in result.frames:
            step = run.result.steps[frame.steps[name]]
            if run.answer in step.variables:
                assert frame.answers[name] == step.variables[run.answer]


def test_the_example_pauses_where_the_code_stops_early():
    result = play(SKIPS_LAST, [3, 5, 2, 9])
    (split,) = result.splits
    frame = result.frames[split.frame]
    assert (split.kind, split.expression, split.line) == ("implementation", "i < n - 1", 3)
    assert frame.element == split.divergence.element == 3
    assert frame.answers == {"expected": 9, "intended": 9, "code": 5}
    assert split.cause == "Your loop stops before the final element."
    # When the others ask whether to read a[3], the code asks too, and leaves the loop.
    asked = next(f for f in result.frames if f.element == 3)
    step = result.runs["code"].result.steps[asked.steps["code"]]
    assert asked.event == "check" and asked.moved == ["expected", "intended", "code"]
    assert step.condition.result is False


@pytest.mark.parametrize(
    ("changes", "code", "values", "kinds"),
    [
        ({}, RIGHT, [3, 5, 2, 9], []),
        ({}, SKIPS_LAST, [3, 5, 2, 9], ["implementation"]),
        ({}, SKIPS_LAST, [9, 5, 2], []),  # the mistake does not show on this input
        (SMALLER, largest(check="a[i] < max"), [3, 5, 2, 9], ["conceptual"]),
        (ZERO, SKIPS_LAST, [-1, -2, -3], ["conceptual"]),  # here the code is right
        (SMALLER, SKIPS_LAST, [3, 5, 2, 9], ["conceptual", "implementation"]),
        (SMALLER, RIGHT, [3, 5, 2, 9], ["conceptual"]),
        ({}, RIGHT, [7], []),
        (ZERO, largest(start="0"), [-4], ["conceptual"]),
        ({}, RIGHT, [-3, -1, -2], []),
        ({}, RIGHT, [4, 4, 4], []),
        ({}, SKIPS_LAST, [4, 4, 4], []),
    ],
)
def test_mistakes_are_shown_only_when_the_result_is_wrong(changes, code, values, kinds):
    result = play(code, values, **changes)
    assert [split.kind for split in result.splits] == kinds
    for split in result.splits:
        other = split.divergence.other
        assert result.runs[other].result.printed_values != [max(values)]


@pytest.mark.parametrize("code", [BACKWARDS, FROM_ZERO])
@pytest.mark.parametrize("values", [[3, 5, 2, 9], [7], [-3, -1, -2], [4, 4]])
def test_another_way_to_the_answer_is_never_a_mistake(code, values):
    result = play(code, values)
    assert result.splits == []


def test_reading_in_another_order_is_matched_by_round():
    result = play(BACKWARDS, [4, 1, 2])
    assert result.runs["code"].index == "k"
    assert all(frame.element is None for frame in result.frames)
    assert {frame.round for frame in result.frames} == {None, 1, 2, 3}


def test_runtime_error_pauses_on_the_error():
    result = play(largest(condition="i <= n"), [3, 5])
    (split,) = result.splits
    code = result.runs["code"].result
    assert split.divergence.kind == "runtime_error"
    assert result.frames[split.frame].steps["code"] == len(code.steps) - 1
    assert code.steps[-1].error.code == "index_out_of_bounds"
    assert result.frames[-1].answers["expected"] == 5  # the others still finish


def test_an_error_is_never_announced_before_it_happens():
    # The answers differ from the first round, but the message is about the last one.
    result = play(largest(condition="i <= n"), [-7, -3, 5, 4], **ZERO)
    (split,) = result.splits
    code = result.runs["code"].result
    assert "past the end" in split.cause
    assert result.frames[split.frame].steps["code"] == len(code.steps) - 1


def test_code_is_compared_with_the_expected_logic_if_the_thinking_crashes():
    result = play(SKIPS_LAST, [3, 5, 2, 9], **TOO_FAR)
    code = next(s for s in result.splits if s.kind == "implementation")
    assert code.divergence.baseline == "expected"
    assert code.cause == "Your loop stops before the final element."


def test_error_in_the_thinking():
    result = play(RIGHT, [3, 5], **TOO_FAR)
    assert [split.kind for split in result.splits] == ["conceptual"]


def test_endless_loop_is_cut_short_but_keeps_its_ending():
    result = play(ENDLESS, [1, 2])
    assert len(result.runs["code"].result.steps) > 1000
    assert len(result.frames) < 60
    (split,) = result.splits
    assert split.divergence.kind == "never_ends"


def test_random_programs_line_up():
    rng = random.Random(6)
    for _ in range(150):
        code = largest(
            start=rng.choice(["a[0]", "0", "a[n-1]"]),
            condition=rng.choice(["i < n", "i < n-1", "i <= n", "i < 2"]),
            check=rng.choice(["a[i] > max", "a[i] < max", "a[i] >= max"]),
        )
        values = [rng.randint(-9, 9) for _ in range(rng.randint(1, 7))]
        changes = rng.choice([{}, ZERO, SMALLER, TOO_FAR])
        result = play(code, values, **changes)
        assert result == replay(PROBLEM, logic(**changes), code, {"a": values})
        printed = {n: (r.result.status, r.result.printed_values) for n, r in result.runs.items()}
        wrong = printed["code"] not in (printed["expected"], printed["intended"])
        assert wrong == any(s.kind == "implementation" for s in result.splits)
        for split in result.splits:
            ran = result.runs[split.divergence.other].result
            here = ran.steps[result.frames[split.frame].steps[split.divergence.other]]
            assert not ran.runtime_error or here.error
            if split.expression:  # what is blamed has already run
                assert split.expression in [s.expression for s in ran.steps[: here.step + 1]]
        assert (printed["intended"] != printed["expected"]) == any(
            s.kind == "conceptual" for s in result.splits
        )


def test_replay_agrees_with_the_report():
    report = check(logic(), SKIPS_LAST)
    finding = report.findings[0]
    split = play(SKIPS_LAST, finding.input["a"]).splits[0]
    assert split.divergence == finding.divergence
    assert (split.cause, split.example) == (finding.explanation.cause, finding.explanation.example)


def post(**changes):
    body = {
        "problem_id": PROBLEM.id,
        "code": SKIPS_LAST,
        "intended_algorithm": logic().model_dump(mode="json"),
        "confirmed": True,
        "input": {"a": [3, 5, 2, 9]},
    }
    return TestClient(app).post("/api/v1/replay", json=body | changes)


def test_endpoint():
    response = post()
    assert response.status_code == 200
    assert response.json()["splits"][0]["expression"] == "i < n - 1"


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"input": None}, 422),
        ({"input": {"a": []}}, 422),
        ({"input": {"a": [2**31]}}, 422),
        ({"confirmed": False}, 422),
        ({"code": "int x = ;"}, 409),
        ({"problem_id": "nope"}, 404),
    ],
)
def test_bad_requests(changes, status):
    assert post(**changes).status_code == status


def test_nothing_is_revealed_while_the_logic_is_unclear():
    unclear = logic(loop_end_condition=None)
    with pytest.raises(NotReady):
        replay(PROBLEM, unclear, SKIPS_LAST, {"a": [1, 2]})
    response = post(intended_algorithm=unclear.model_dump(mode="json"))
    assert response.status_code == 409
    assert set(response.json()) == {"detail", "code"}


FIXTURES = Path(__file__).parents[2] / "frontend/src/fixtures/replays.json"
SHARED = {
    "example": (SKIPS_LAST, [3, 5, 2, 9], {}),
    "same": (RIGHT, [4, 4], {}),
    "both": (SKIPS_LAST, [3, 5, 2, 9], SMALLER),
    "thinking": (largest(start="0"), [-4], ZERO),
    "backwards": (BACKWARDS, [4, 1], {}),
    "error": (largest(condition="i <= n"), [7], {}),
}


def test_interface_fixtures_are_real_replays():
    """The interface tests play these. To renew them, delete the file and run this test."""
    real = {
        name: replay(PROBLEM, logic(**changes), code, {"a": values}).model_dump(mode="json")
        for name, (code, values, changes) in SHARED.items()
    }
    # The same example students that the website plays for the other problems.
    examples = json.loads((FIXTURES.parent / "examples.json").read_text(encoding="utf-8"))
    for name in ("linear-search", "binary-search", "bubble-sort", "sum-of-array", "count-even"):
        thinking = IntendedAlgorithm.model_validate(examples[name]["savedLogic"])
        done = replay(PROBLEMS[name], thinking, examples[name]["code"], PROBLEMS[name].example)
        real[name] = done.model_dump(mode="json")
    # A search from the right. The elements it has not reached yet are not skipped.
    found = replay(
        PROBLEMS["last-occurrence"], problem_logic("last-occurrence"), FROM_RIGHT,
        {"a": [3, 1, 3, 7], "target": 3},
    )  # fmt: skip
    real["last-occurrence"] = found.model_dump(mode="json")
    same_as_file(FIXTURES, real)


def test_interface_problem_list_is_real():
    listed = TestClient(app).get("/api/v1/problems").json()
    same_as_file(FIXTURES.with_name("problems.json"), listed)


def same_as_file(path: Path, real) -> None:
    if not path.exists():
        path.write_text(json.dumps(real, separators=(",", ":")) + "\n", encoding="utf-8")
    assert json.loads(path.read_text(encoding="utf-8")) == real
