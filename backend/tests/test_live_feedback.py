"""Real Prism, Translate, Bulbul and Saaras. The speech is synthetic."""

import base64

import pytest
from fastapi.testclient import TestClient
from test_comparison import SMALLER, ZERO, logic
from test_execution import SKIPS_LAST, largest

from app.config import get_settings
from app.main import app

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not get_settings().sarvam_api_key.get_secret_value(), reason="SARVAM_API_KEY not set"
    ),
]
SAID = (
    "Modati element ni max lo pettukuntanu. Tarvata index 1 nundi n-1 varaku velli, prathi "
    "element max kanna pedda ga unte max ni aa element tho update chestanu. Chivariki max "
    "print chestanu."
)
RIGHT = largest()


def post(path, code, changes=None, **more):
    request = {
        "intended_algorithm": logic(**(changes or {})).model_dump(mode="json"),
        "confirmed": True,
        "code": code,
    }
    response = TestClient(app).post(f"/api/v1/{path}", json={**request, **more})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize(
    ("code", "changes", "said", "idea"),
    [
        (SKIPS_LAST, {}, SAID, "loop_end"),
        (RIGHT.replace("a[i] > max", "a[i] < max"), {}, SAID, "direction"),
        (RIGHT.replace("max = a[i];", "max = i;"), {}, SAID, "index_or_value"),
        (RIGHT.replace("a[i] > max", "max = a[i]"), {}, SAID, "assign_or_compare"),
        (RIGHT.replace("max = a[i];", "{ max = a[i]; break; }"), {}, SAID, "first_is_enough"),
        (RIGHT, SMALLER, "max is a[0]. From i = 1 while i < n, if a[i] < max, max = a[i].", "direction"),
    ],
)
def test_prism_names_the_idea(code, changes, said, idea):
    (mistake,) = post("misconceptions", code, changes, explanation=said)["mistakes"]
    assert mistake["suggestions"][0]["idea"] == idea, mistake


def test_two_mistakes_get_their_own_ideas():
    said = "max starts at 0. From i = 1 while i < n, if a[i] > max then max = a[i]. Print max."
    first, second = post("misconceptions", SKIPS_LAST, ZERO, explanation=said)["mistakes"]
    assert first["suggestions"][0]["idea"] in ("fixed_start", "counts_from_one"), first
    assert second["suggestions"][0]["idea"] == "loop_end", second


@pytest.mark.parametrize("language", ["te-IN", "ta-IN", "hi-IN", "en-IN"])
@pytest.mark.parametrize("mistake", ["skips", "smaller"])
def test_speech_can_be_understood_again(language, mistake):
    """Saaras must hear the right language, and the condition, in Bulbul's speech."""
    from app.main import get_client

    code, changes, kind = (
        (SKIPS_LAST, {}, "implementation") if mistake == "skips" else (RIGHT, SMALLER, "conceptual")
    )
    clip = post("feedback", code, changes, kind=kind, language=language, idea="loop_end")
    heard = get_client().speech_to_text.transcribe(
        file=("clip.mp3", base64.b64decode(clip["audio"]), "audio/mpeg"),
        model="saaras:v4",
        mode="codemix",
        language_code="unknown",
    )
    print(clip["text"], "\n ->", heard.transcript)
    assert heard.language_code == language
    text = heard.transcript.lower().replace(" ", "")
    if mistake == "skips":
        assert any(form in text for form in ("i<n-1", "ilessthannminus1")), heard.transcript
