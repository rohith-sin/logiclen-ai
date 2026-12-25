"""Speech checks against the real Saaras and Sarvam 105B APIs: pytest -m live

The speech is SYNTHETIC. Bulbul reads the sentences below once and the audio is
cached in tests/.audio_cache, which Git ignores. Passing here shows that the pipeline
works for a language, not how well it handles real students, accents or rooms.
"""

import base64
from pathlib import Path

import pytest
from cases import differences
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app, get_client, get_extractor
from app.problems import PROBLEMS

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not get_settings().sarvam_api_key.get_secret_value(), reason="SARVAM_API_KEY not set"
    ),
]

CACHE = Path(__file__).parent / ".audio_cache"

# name: language, sentence, words the transcript must keep, expected intent
SPEECH = {
    "telugu_english_partial": (
        "te-IN",
        "First element ని maximum గా consider చేసి, remaining elements అన్నీ compare చేస్తా.",
        ["first element", "maximum", "remaining elements", "compare"],
        ("max=a[0]", "i=1", "i<n", None, None, None),
    ),
    "telugu_english_wrong": (
        "te-IN",
        "max ని zero తో start చేసి, index one నుండి loop run చేస్తాను. a of i, max కంటే "
        "చిన్నది అయితే max ని update చేస్తాను. చివరికి max print చేస్తాను.",
        # "a of i" is left out: Saaras often hears it as "If i" in this sentence. The
        # student can fix that while reviewing the transcript.
        ["max", "index", "loop", "చిన్నది", "print"],
        ("max=0", "i=1", None, "a[i]<max", "max=a[i]", "print(max)"),
    ),
    "telugu": (
        "te-IN",
        "మొదటి సంఖ్యను పెద్దదిగా తీసుకుంటాను. మిగతా సంఖ్యలను ఒక్కొక్కటిగా పోల్చి, "
        "పెద్దది వస్తే మార్చుకుంటాను.",
        ["మొదటి సంఖ్యను", "మిగతా"],
        ("max=a[0]", "i=1", "i<n", "a[i]>max", "max=a[i]", None),
    ),
    "tamil_english": (
        "ta-IN",
        "First element-ஐ maximum-ஆ எடுத்துக்கிட்டு, மீதி elements எல்லாத்தையும் compare "
        "பண்ணுவேன். பெரியதா இருந்தா max-ஐ update பண்ணுவேன்.",
        ["first element", "elements", "பெரியதா", "max"],
        ("max=a[0]", "i=1", "i<n", "a[i]>max", "max=a[i]", None),
    ),
    "hindi_english_wrong": (
        "hi-IN",
        "पहले element को max मान लूँगा, फिर बाकी सारे elements check करूँगा। अगर element "
        "max से छोटा है तो max को update करूँगा। आखिर में max print करूँगा।",
        ["element", "max", "छोटा", "print"],
        ("max=a[0]", "i=1", "i<n", "a[i]<max", "max=a[i]", "print(max)"),
    ),
    "english_wrong": (
        "en-IN",
        "I start max at zero. I loop i from one while i is less than or equal to n. If a of i "
        "is smaller than max, I set max to a of i. Then I print max.",
        ["zero", "less than or equal to n", "smaller than max"],
        ("max=0", "i=1", "i<=n", "a[i]<max", "max=a[i]", "print(max)"),
    ),
}


def speech(name: str) -> bytes:
    path = CACHE / f"{name}.wav"
    if not path.exists():
        language, text, _, _ = SPEECH[name]
        reply = get_client().text_to_speech.convert(
            text=text,
            language_code=language,
            model="bulbul:v3",
            speaker="shubh",
            speech_sample_rate=16000,
        )
        CACHE.mkdir(exist_ok=True)
        path.write_bytes(base64.b64decode(reply.audios[0]))
    return path.read_bytes()


@pytest.mark.parametrize("name", SPEECH)
def test_synthetic_speech_to_intent(name):
    language, _, keep, expected = SPEECH[name]
    response = TestClient(app).post(
        f"/api/v1/transcriptions?language={language}",
        content=speech(name),
        headers={"Content-Type": "audio/wav"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["language_code"], body["warnings"]) == (language, [])
    transcript = body["transcript"]
    assert [word for word in keep if word not in transcript.lower()] == []

    # The student would confirm the transcript here.
    result = get_extractor().extract(PROBLEMS["largest-element"], transcript)
    assert differences(result.intended_algorithm, expected) == [], transcript
