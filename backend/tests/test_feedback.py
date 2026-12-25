"""Prism only suggests, and nothing is spoken unless its facts survived translation."""

import base64
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from test_comparison import PROBLEM, SMALLER, ZERO, logic
from test_execution import SKIPS_LAST, largest

from app.comparison import compare
from app.feedback import Speaker, keeps_facts, spoken, write_script
from app.languages import LANGUAGES
from app import main
from app.main import app, get_classifier, get_speaker
from app.misconceptions import IDEAS, Classifier, suggest

RIGHT = largest()
MP3 = base64.b64encode(b"sound").decode()


class Fake:
    """Stands in for SarvamAI's decisions, text and text_to_speech."""

    def __init__(self, probabilities=None, translations=(), starts="మీ "):
        self.starts = starts
        self.probabilities = probabilities or {"loop_end": 0.85, "slip": 0.1}
        self.translations = list(translations)
        self.asked, self.translated, self.said = [], [], []
        self.decisions = SimpleNamespace(create=self.create)
        self.text = SimpleNamespace(translate=self.translate)
        self.text_to_speech = SimpleNamespace(convert=self.convert)

    def create(self, **kwargs):
        self.asked.append(kwargs)
        answer = SimpleNamespace(probabilities=self.probabilities)
        return SimpleNamespace(answers={name: answer for name in kwargs["questions"]})

    def translate(self, **kwargs):
        self.translated.append(kwargs)
        change = self.translations.pop(0) if self.translations else (lambda text: text)
        return SimpleNamespace(translated_text=self.starts + change(kwargs["input"]))

    def convert(self, **kwargs):
        self.said.append(kwargs)
        return SimpleNamespace(audios=[MP3])


@pytest.fixture
def client():
    def build(fake):
        speaker = Speaker(fake, "mayura:v1", "bulbul:v4-flash")
        app.dependency_overrides[get_speaker] = lambda: speaker
        app.dependency_overrides[get_classifier] = lambda: Classifier(fake, "sarvam-prism")
        return TestClient(app)

    yield build
    app.dependency_overrides.clear()


def body(code=SKIPS_LAST, changes=None, **more):
    return {
        "intended_algorithm": logic(**(changes or {})).model_dump(mode="json"),
        "confirmed": True,
        "code": code,
        **more,
    }


def ask(client, **more):
    return client.post("/api/v1/misconceptions", json=body(explanation="first is max", **more))


def hear(client, language="te-IN", kind="implementation", **more):
    return client.post("/api/v1/feedback", json=body(language=language, kind=kind, **more))


# Prism


def test_one_clear_idea():
    result = suggest("implementation", {"slip": 0.1, "loop_end": 0.85, "direction": 0.05})
    assert result.likely
    assert [s.idea for s in result.suggestions] == ["loop_end"]


def test_two_possible_ideas_are_both_shown():
    result = suggest("implementation", {"counts_from_one": 0.6, "loop_end": 0.26, "slip": 0.14})
    assert not result.likely
    assert [s.idea for s in result.suggestions] == ["counts_from_one", "loop_end"]


def test_an_unsure_answer_suggests_nothing():
    assert suggest("conceptual", {"direction": 0.3, "loop_end": 0.3}).suggestions == []


def test_prism_sees_the_mistake_but_never_the_reference(client):
    fake = Fake()
    result = ask(client(fake), changes=ZERO).json()
    assert [m["kind"] for m in result["mistakes"]] == ["conceptual", "implementation"]
    (sent,) = fake.asked  # both mistakes in one request
    assert "slip" not in sent["questions"]["conceptual"]["criteria"]
    assert "slip" in sent["questions"]["implementation"]["criteria"]
    assert "stops before" in sent["questions"]["implementation"]["instructions"]["what_goes_wrong"]
    assert "a[0]" not in str(sent["state"]["logic_the_student_confirmed"])


def test_an_option_we_did_not_offer_is_ignored(client):
    response = ask(client(Fake({"invented": 0.99, "loop_end": 0.9})))
    assert response.json()["mistakes"][0]["suggestions"][0]["idea"] == "loop_end"
    assert ask(client(Fake({"invented": 0.99}))).status_code == 502


def test_ideas_never_give_the_fix():
    for idea in IDEAS.values():
        assert idea.question.endswith("?")
        assert not re.search(r"should be|change it to|use i <|instead of", idea.thought + idea.question)


@pytest.mark.parametrize("send", [ask, hear])
def test_nothing_is_sent_without_a_mistake(client, send):
    fake = Fake()
    response = send(client(fake), code=RIGHT)
    assert (response.status_code, response.json()["code"]) == (409, "no_mistake")
    assert not (fake.asked or fake.translated or fake.said)


# What is said


def script(code=SKIPS_LAST, question=None, **changes):
    finding = compare(PROBLEM, logic(**changes), code).findings[0]
    return write_script(finding, code, question)


def test_script_uses_the_report_and_keeps_code_apart():
    assert script(question="What is the last value of `i`?") == (
        "Your loop stops before the final element. On input [1, 2], index 1 is skipped because "
        "`i < n - 1` is false. Look at line 3 again. What is the last value of `i`?"
    )
    text = script(RIGHT, **SMALLER)
    assert "`a[i] < max` is false, so `max` stays 1." in text
    assert "In the expected logic, the answer at this point is 2." in text
    assert "line" not in text  # there is no code line to look at


def test_a_variable_named_like_a_word_does_not_break_the_sentence():
    code = SKIPS_LAST.replace("max", "index")
    assert "index 1 is skipped" in script(code)


@pytest.mark.parametrize(
    ("text", "sound"),
    [
        ("`a[i] <= max` is true", "a of i less than or equal to max is true"),
        ("`i < n - 1`", "i less than n minus 1"),
        ("`max = a[i]`", "max equals a of i"),
        ("On input [-1, 2], `max` is -1.", "On input minus 1, 2, max is minus 1."),
        ("`i++`", "i plus plus"),
    ],
)
def test_spoken_form(text, sound):
    assert spoken(text) == sound


@pytest.mark.parametrize(
    ("translated", "kept"),
    [
        ("మీ `i < n - 1` false, index 1, [1, 2]", True),
        ("[1, 2] లో index 1, `i < n - 1` false", True),  # another word order
        ("మీ `i <= n - 1` false, index 1, [1, 2]", False),
        ("మీ i < n - 1 false, index 1, [1, 2]", False),
        ("మీ `i < n - 1` false, index 2, [1, 2]", False),
        ("మీ `i < n - 1` false, [1, 2]", False),
        ("your `i < n - 1` false, index 1, [1, 2]", False),  # not translated
    ],
)
def test_changed_facts_are_noticed(translated, kept):
    source = "On input [1, 2], index 1 is skipped because `i < n - 1` is false."
    assert keeps_facts(source, translated, "te-IN") is kept


def test_feedback_is_translated_then_spoken(client):
    fake = Fake()
    result = hear(client(fake), idea="loop_end").json()
    assert result["text"].startswith("మీ ") and "`i < n - 1`" in result["text"]
    assert result["english"].endswith(IDEAS["loop_end"].question)
    assert base64.b64decode(result["audio"]) == b"sound"
    (said,) = fake.said
    assert "i less than n minus 1" in said["text"] and "`" not in said["text"]
    assert (said["language_code"], said["model"]) == ("te-IN", "bulbul:v4-flash")


FIRST_LETTER = {
    "te-IN": "అ", "ta-IN": "அ", "hi-IN": "अ", "kn-IN": "ಅ", "ml-IN": "അ", "mr-IN": "अ",
    "bn-IN": "অ", "gu-IN": "અ", "pa-IN": "ਅ", "od-IN": "ଅ",
}  # fmt: skip


@pytest.mark.parametrize("language", FIRST_LETTER)
def test_every_language_has_its_own_voice_and_script(client, language):
    fake = Fake(starts=FIRST_LETTER[language])
    assert hear(client(fake), language).status_code == 200
    (said,) = fake.said
    tag = "or" if language == "od-IN" else language[:2]
    assert said["language_code"] == language and f"_{tag}_" in said["speaker"]
    assert set(LANGUAGES) == {*FIRST_LETTER, "en-IN"}
    # A translation in another script is not used. Hindi and Marathi share one.
    fake = Fake(starts="అ" if language != "te-IN" else "அ")
    assert hear(client(fake), language).json()["code"] == "translation_changed"


def test_english_needs_no_translation(client):
    fake = Fake()
    result = hear(client(fake), "en-IN").json()
    assert result["text"] == result["english"]
    assert not fake.translated


def test_a_wrong_translation_is_tried_again_and_never_spoken(client):
    def wrong(text):
        return text.replace("<", ">")

    fake = Fake(translations=[wrong])
    assert "`i < n - 1`" in hear(client(fake)).json()["text"]
    assert [t["mode"] for t in fake.translated] == ["modern-colloquial", "code-mixed"]

    fake = Fake(translations=[wrong, wrong])
    response = hear(client(fake))
    assert (response.status_code, response.json()["code"]) == (502, "translation_changed")
    assert fake.said == []


def test_the_same_clip_is_paid_for_once(client, fresh_limits):
    fake = Fake()
    http = client(fake)
    first = hear(http)
    spent = dict(fresh_limits._store._used)
    assert hear(http).json() == first.json()
    assert (len(fake.translated), len(fake.said)) == (1, 1)
    assert fresh_limits._store._used == spent
    fake.starts = "अ"
    assert hear(http, "hi-IN").status_code == 200
    assert len(fake.translated) == 2


def test_one_comparison_serves_the_report_the_reason_and_the_voice(client, monkeypatch):
    main._compare.cache_clear()
    runs = []
    monkeypatch.setattr(main, "compare", lambda *a: runs.append(a) or compare(*a))
    http = client(Fake())
    code = SKIPS_LAST + "\n// a program of its own"
    assert http.post("/api/v1/compare", json=body(code)).status_code == 200
    assert [ask(http, code=code).status_code, hear(http, code=code).status_code] == [200, 200]
    assert len(runs) == 1
    http.post("/api/v1/compare", json=body(code, input={"a": [4, 9]}))
    http.post("/api/v1/compare", json=body(code, ZERO))
    assert len(runs) == 3  # another input or other logic is another comparison


def test_each_mistake_can_be_heard(client):
    http = client(Fake())
    thinking = hear(http, "en-IN", "conceptual", changes=ZERO).json()["text"]
    code = hear(http, "en-IN", "implementation", changes=ZERO).json()["text"]
    assert thinking.startswith("Your logic") and code.startswith("Your loop")
    assert hear(http, "en-IN", "conceptual").status_code == 409  # only the code is wrong


@pytest.mark.parametrize("more", [{"language": "fr-FR"}, {"kind": "other"}, {"text": "say this"}])
def test_other_text_and_languages_are_refused(client, more):
    fake = Fake()
    request = {**body(language="te-IN", kind="implementation"), **more}
    assert client(fake).post("/api/v1/feedback", json=request).status_code == 422
    assert not fake.said


def test_daily_voice_allowance(client, fresh_limits):
    fresh_limits._settings.daily_budget_rupees = 0
    fake = Fake()
    assert hear(client(fake), "en-IN").json()["code"] == "daily_limit_reached"
    assert not fake.said


def test_feedback_has_its_own_limit_per_minute(client, fresh_limits):
    fresh_limits._settings.visitor_feedback_per_minute = 2
    http = client(Fake())
    assert [ask(http).status_code for _ in range(3)] == [200, 200, 429]
