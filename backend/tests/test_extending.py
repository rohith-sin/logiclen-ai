"""Adding a problem must need data only, and a forgotten part must be noticed at once."""

import pytest
from array_cases import EVEN
from fastapi.testclient import TestClient
from problem_cases import logic

from app.comparison import compare, replay
from app.comparison.explain import Explainer
from app.comparison.logic import write_scan
from app.comparison.reference import REFERENCES
from app.comparison.registry import ENGINES, KNOWN, Engine, Known
from app.families import FAMILIES, Family
from app.main import app
from app.misconceptions import IDEAS, ideas_for
from app.problems import PROBLEMS, Example, InputSpec, Problem
from app.problems.steps import COUNT_CHANGES, COUNT_STARTS, LOOP_END, LOOP_START, PRINTED, step

CONCEPTS = {"Largest and smallest", "Totals and counting", "Searching", "Sorting"}


def test_every_family_and_problem_is_registered():
    assert set(ENGINES) == set(FAMILIES)
    assert set(REFERENCES) == set(PROBLEMS) >= set(KNOWN)
    assert {p.shape for p in PROBLEMS.values()} == set(FAMILIES)


@pytest.mark.parametrize("name", PROBLEMS)
def test_the_data_of_a_problem_fits_together(name):
    problem = PROBLEMS[name]
    assert problem.id == name and problem.concept in CONCEPTS
    assert {s.about for s in problem.steps} - {None} <= set(problem.variables)
    assert set(ideas_for(problem)) <= set(IDEAS) and "slip" in ideas_for(problem)
    # The worked example in the prompt must be another problem.
    assert not (problem.family.prompt_example == "count" and name == "count-even")


def test_a_problem_with_an_unknown_family_is_refused():
    with pytest.raises(ValueError, match="no family named"):
        Problem(**{**PROBLEMS["count-even"].__dict__, "shape": "circle"})


# A temporary problem, for these tests only. It is all that has to be written.
COUNT_BELOW_ZERO = Problem(
    id="count-negative",
    title="Count Negative Numbers",
    statement="Given an array of n integers, print how many of them are below 0.",
    constraints=["1 to 30 elements"],
    concept="Totals and counting",
    difficulty="Easy",
    practises=["comparison"],
    topics=["Arrays", "Counting"],
    shape="collect",
    variables={"a": "the input array", "n": "its length", "i": "the index", "count": "the count"},
    steps=[
        COUNT_STARTS,
        LOOP_START,
        LOOP_END,
        step("comparison", "Each time, check", "What do you check?", "condition", "the test"),
        COUNT_CHANGES,
        PRINTED,
    ],
    inputs=[InputSpec(name="a", kind="array", length_name="n")],
    example={"a": [3, -4, 0, -1]},
    example_output="2",
    more_examples=[Example(input={"a": [5]}, output="0", note="Nothing is below 0.")],
)
SOLUTION = {**REFERENCES["count-even"], "comparison": "a[i] < 0"}
CODE = EVEN.replace("a[i] % 2 == 0", "a[i] < 0")


@pytest.fixture
def added(monkeypatch):
    monkeypatch.setitem(PROBLEMS, "count-negative", COUNT_BELOW_ZERO)
    monkeypatch.setitem(REFERENCES, "count-negative", SOLUTION)
    return TestClient(app)


@pytest.mark.parametrize(
    ("old", "new", "cause"),
    [
        ("i < n;", "i < n - 1;", "stops before the final element"),
        ("a[i] < 0", "a[i] <= 0", "different decision"),
        ("count = 0", "count = 1", "every result is 1 too high"),
        ("count = count + 1;", "{ count++; break; }", "leaves the loop before every element"),
        ("count + 1", "count + a[i]", "wrong value in count"),
        ("int count = 0", "int count", "before it is given a value"),
    ],
)
def test_a_new_problem_needs_only_data(added, old, new, cause):
    problem, thinking = PROBLEMS["count-negative"], logic("count-negative")
    assert compare(problem, thinking, CODE).verdict == "correct"
    report = compare(problem, thinking, CODE.replace(old, new))
    finding = report.findings[0]
    assert report.verdict == "implementation"
    assert cause in finding.explanation.cause + finding.explanation.example
    assert replay(problem, thinking, CODE.replace(old, new), finding.input).splits


def test_a_new_problem_works_through_the_api(added):
    listed = {p["id"]: p for p in added.get("/api/v1/problems").json()}
    assert listed["count-negative"]["concept"] == "Totals and counting"
    assert "a[i] < 0" not in str(listed["count-negative"])
    body = {
        "problem_id": "count-negative",
        "intended_algorithm": logic("count-negative", comparison="a[i] > 0").model_dump(mode="json"),
        "confirmed": True,
        "code": CODE,
    }
    report = added.post("/api/v1/compare", json=body).json()
    assert report["verdict"] == "explanation_differs"
    assert report["findings"][0]["steps_to_review"] == ["comparison"]


def test_named_results_are_optional_data(added, monkeypatch):
    known = Known([("counts zeros as well", lambda v: [sum(x <= 0 for x in v["a"])])])
    monkeypatch.setitem(KNOWN, "count-negative", known)
    code = CODE.replace("a[i] < 0", "a[i] <= 0")
    report = compare(PROBLEMS["count-negative"], logic("count-negative"), code)
    assert report.findings[0].explanation.cause == "Your code counts zeros as well."


# Problems about plain numbers come later. The engine must already run without an array.

POWER = {
    **COUNT_BELOW_ZERO.__dict__,
    "id": "power-of-two",
    "shape": "numbers",
    "variables": {"n": "the input", "i": "the counter", "p": "the result"},
    "inputs": [InputSpec(name="n", kind="int", smallest=0, largest=20)],
    "steps": [COUNT_STARTS, LOOP_START, LOOP_END, COUNT_CHANGES, PRINTED],
    "example": {"n": 5},
    "example_output": "32",
    "more_examples": [],
    "ideas": ("slip",),
}


def test_a_family_without_an_array_can_be_added(monkeypatch):
    monkeypatch.setitem(FAMILIES, "numbers", Family("One loop over numbers.", matched_by="round"))
    engine = Engine(write_scan, Explainer, lambda problem: ({"n": n} for n in range(21)))
    monkeypatch.setitem(ENGINES, "numbers", engine)
    monkeypatch.setitem(PROBLEMS, "power-of-two", Problem(**POWER))
    steps = {
        "initialisation": "p = 1", "loop_start": "i = 1", "loop_end_condition": "i <= n",
        "update": "p = p * 2", "output": "print(p)",
    }  # fmt: skip
    monkeypatch.setitem(REFERENCES, "power-of-two", steps)
    problem, thinking = PROBLEMS["power-of-two"], logic("power-of-two")
    code = 'int p = 1;\nfor (int i = 1; i <= n; i++)\n    p *= 2;\nprintf("%d", p);'
    assert compare(problem, thinking, code).verdict == "correct"
    report = compare(problem, thinking, code.replace("<= n", "< n"))
    assert report.verdict == "implementation" and report.findings[0].input == {"n": 1}
    assert "n = 1" in report.findings[0].explanation.example
    player = replay(problem, thinking, code.replace("<= n", "< n"), {"n": 3})
    assert len(player.splits) == 1 and player.runs["code"].answer == "p"
