"""The five newer problems with stand-ins for Sarvam: reading, languages, voice and likely reasons.

The stand-ins return answers written by hand, so this tests our own code and not the models.
"""

import pytest
from problem_cases import WRONG_CODE, logic, problem
from test_feedback import Fake, client  # noqa: F401  a fixture
from test_problems import GONE, found, read

from app.comparison import compare
from app.intent import build_messages
from app.languages import LANGUAGES
from app.misconceptions import ideas_for
from app.problems import PROBLEMS

NEWEST = ["smallest-element", "sum-of-array", "count-even", "count-occurrences", "last-occurrence"]
SUM_SAID = "Sum starts at 0. I visit every element and add a[i] to sum. Then I print sum."


def total(**changes):
    return {
        "initialisation": found("Sum starts at 0", "sum = 0"),
        "loop_start": found("visit every element", "i = 0", status="implied"),
        "loop_end_condition": found("visit every element", "i < n", "every element", "implied"),
        "comparison": {**GONE, "deciding_words": None},
        "update": found("add a[i] to sum", "sum = sum + a[i]"),
        "output": found("I print sum", "print(sum)"),
        "alternative_readings": [],
        **changes,
    }


def test_a_total_needs_no_check_and_is_not_asked_about_one():
    logic, fake = read(total(), name="sum-of-array", text=SUM_SAID)
    assert logic.ambiguities == [] and logic.comparison.status == "missing"
    code = 'int s = 0;\nfor (int i = 0; i < n; i++) s += a[i];\nprintf("%d", s);'
    assert compare(problem("sum-of-array"), logic, code).verdict == "correct"


def test_a_check_that_the_student_did_describe_is_kept():
    text = SUM_SAID.replace("every element and", "every element and if a[i] is above 0 I")
    check = found("if a[i] is above 0", "a[i] > 0", "above")
    logic, _ = read(
        total(comparison=check, update=found("I add a[i] to sum", "sum = sum + a[i]")),
        name="sum-of-array", text=text,
    )  # fmt: skip
    assert logic.comparison.expression == "a[i] > 0"


def test_even_without_a_way_to_test_it_becomes_a_question():
    text = "count starts at 0. I visit every element, count the even ones and print count."
    logic, _ = read(
        {
            "initialisation": found("count starts at 0", "count = 0"),
            "loop_start": found("visit every element", "i = 0", status="implied"),
            "loop_end_condition": found("visit every element", "i < n", "every element", "implied"),
            "comparison": {**GONE, "deciding_words": None},
            "update": GONE,
            "output": found("print count", "print(count)"),
            "alternative_readings": [],
        },
        name="count-even", text=text,
    )  # fmt: skip
    assert [q.step for q in logic.ambiguities] == ["comparison", "update"]
    assert "%" not in str(logic.ambiguities)


@pytest.mark.parametrize("name", NEWEST)
def test_the_prompt_teaches_with_another_problem(name):
    prompt = str(build_messages(PROBLEMS[name], "said")).split("Example, for a different problem")[1]
    prompt = prompt.split("Steps for this problem")[0]
    if name.startswith(("count", "sum")):
        assert "count" not in prompt and "sum " not in prompt and "% 2" not in prompt


@pytest.mark.parametrize("name", NEWEST)
def test_ideas_do_not_talk_about_another_problem(name):
    text = str(ideas_for(PROBLEMS[name])).casefold()
    if name == "smallest-element":
        assert "largest" not in text
    if name.startswith(("count", "sum")):
        assert "largest" not in text and "smallest" not in text
    if name == "last-occurrence":
        assert "stops too" not in text


# One letter of each script, as test_feedback.py uses them.
LETTERS = dict(zip(
    ["te-IN", "ta-IN", "hi-IN", "kn-IN", "ml-IN", "mr-IN", "bn-IN", "gu-IN", "pa-IN", "od-IN", "en-IN"],
    "\u0c2e \u0bae \u092e \u0cae \u0d2e \u092e \u09ae \u0aae \u0a2e \u0b2e m".split(),
))  # fmt: skip


def request(name, **more):
    return {
        "problem_id": name,
        "intended_algorithm": logic(name).model_dump(mode="json"),
        "confirmed": True,
        "code": WRONG_CODE[name][0][0],
        **more,
    }


def test_every_language_is_covered():
    assert set(LETTERS) == set(LANGUAGES)


@pytest.mark.parametrize("language", LETTERS)
@pytest.mark.parametrize("name", NEWEST)
def test_a_mistake_can_be_heard_in_every_language(client, name, language):  # noqa: F811
    fake = Fake(starts=LETTERS[language] + " ")
    body = request(name, kind="implementation", language=language)
    answer = client(fake).post("/api/v1/feedback", json=body)
    assert answer.status_code == 200 and answer.json()["audio"]
    assert bool(fake.translated) is (language != "en-IN")


@pytest.mark.parametrize("name", NEWEST)
def test_prism_chooses_only_from_the_ideas_of_the_problem(client, name):  # noqa: F811
    fake = Fake(probabilities={"loop_end": 0.9, "slip": 0.1})
    body = request(name, explanation="I visit every element")
    mistakes = client(fake).post("/api/v1/misconceptions", json=body).json()["mistakes"]
    offered = fake.asked[0]["questions"]["implementation"]["criteria"]
    assert set(offered) == set(PROBLEMS[name].ideas)
    assert mistakes[0]["suggestions"][0]["idea"] == "loop_end"
