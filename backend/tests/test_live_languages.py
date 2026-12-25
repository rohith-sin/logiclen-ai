"""Seven more languages, against the real Sarvam APIs: pytest -m live

The speech is SYNTHETIC, made once by Bulbul and cached, and the sentences were not written or
checked by native speakers. Passing shows that every step works and that a student's mistake is
kept, not how well LogicLens hears real students.
"""

import base64

import pytest
from cases import differences
from fastapi.testclient import TestClient
from test_comparison import logic
from test_execution import SKIPS_LAST
from test_live_voice import CACHE

from app.config import get_settings
from app.languages import LANGUAGES
from app.main import app, get_client, get_extractor
from app.problems import PROBLEMS

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not get_settings().sarvam_api_key.get_secret_value(), reason="SARVAM_API_KEY not set"
    ),
]

# The same wrong idea in each language: update when the element is SMALLER than max.
SENTENCES = {
    "kn-IN": (
        "First element ಅನ್ನು max ಅಂತ ತಗೋತೀನಿ. Index one ಇಂದ i less than n ತನಕ loop ಮಾಡ್ತೀನಿ. "
        "Element max ಗಿಂತ ಚಿಕ್ಕದಾಗಿದ್ರೆ max ಅನ್ನು update ಮಾಡ್ತೀನಿ. ಕೊನೆಗೆ max print ಮಾಡ್ತೀನಿ."
    ),
    "ml-IN": (
        "First element max ആയി എടുക്കും. Index one മുതൽ i less than n വരെ loop ചെയ്യും. "
        "Element max-നേക്കാൾ ചെറുതാണെങ്കിൽ max update ചെയ്യും. അവസാനം max print ചെയ്യും."
    ),
    "mr-IN": (
        "पहिला element max म्हणून घेतो. Index one पासून i less than n पर्यंत loop चालवतो. "
        "Element max पेक्षा लहान असेल तर max update करतो. शेवटी max print करतो."
    ),
    "bn-IN": (
        "প্রথম element টা max হিসেবে নেব। Index one থেকে i less than n পর্যন্ত loop চালাব। "
        "Element যদি max এর চেয়ে ছোট হয় তাহলে max update করব। শেষে max print করব।"
    ),
    "gu-IN": (
        "પહેલા element ને max તરીકે લઈશ. Index one થી i less than n સુધી loop ચલાવીશ. "
        "Element max કરતાં નાનો હોય તો max update કરીશ. છેલ્લે max print કરીશ."
    ),
    "pa-IN": (
        "ਪਹਿਲੇ element ਨੂੰ max ਮੰਨ ਲਵਾਂਗਾ। Index one ਤੋਂ i less than n ਤੱਕ loop ਚਲਾਵਾਂਗਾ। "
        "ਜੇ element max ਤੋਂ ਛੋਟਾ ਹੈ ਤਾਂ max update ਕਰਾਂਗਾ। ਅਖੀਰ ਵਿੱਚ max print ਕਰਾਂਗਾ।"
    ),
    "od-IN": (
        "ପ୍ରଥମ element କୁ max ଭାବେ ନେବି। Index one ରୁ i less than n ପର୍ଯ୍ୟନ୍ତ loop ଚଲାଇବି। "
        "Element ଯଦି max ଠାରୁ ଛୋଟ ହୁଏ ତେବେ max update କରିବି। ଶେଷରେ max print କରିବି।"
    ),
}
WRONG_IDEA = ("max=a[0]", "i=1", "i<n", "a[i]<max", "max=a[i]", "print(max)")


def read(text):
    return get_extractor().extract(PROBLEMS["largest-element"], text).intended_algorithm


@pytest.mark.parametrize("language", SENTENCES)
def test_typed_explanation_keeps_the_mistake(language):
    assert differences(read(SENTENCES[language]), WRONG_IDEA) == []


@pytest.mark.parametrize("language", SENTENCES)
def test_spoken_explanation_keeps_the_mistake(language):
    path = CACHE / f"language_{language}.wav"
    if not path.exists():
        reply = get_client().text_to_speech.convert(
            text=SENTENCES[language],
            language_code=language,
            model=get_settings().sarvam_voice_model,
            speaker=LANGUAGES[language].voice,
            output_audio_codec="wav",
            speech_sample_rate=16000,
        )
        CACHE.mkdir(exist_ok=True)
        path.write_bytes(base64.b64decode(reply.audios[0]))
    response = TestClient(app).post(
        f"/api/v1/transcriptions?language={language}",
        content=path.read_bytes(),
        headers={"Content-Type": "audio/wav"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    print(body["transcript"])
    assert body["language_code"] == language
    assert differences(read(body["transcript"]), WRONG_IDEA) == [], body["transcript"]


@pytest.mark.parametrize("language", SENTENCES)
def test_spoken_feedback_can_be_understood_again(language):
    response = TestClient(app).post(
        "/api/v1/feedback",
        json={
            "intended_algorithm": logic().model_dump(mode="json"),
            "confirmed": True,
            "code": SKIPS_LAST,
            "kind": "implementation",
            "language": language,
        },
    )
    assert response.status_code == 200, response.text
    clip = response.json()
    heard = get_client().speech_to_text.transcribe(
        file=("clip.mp3", base64.b64decode(clip["audio"]), "audio/mpeg"),
        model="saaras:v4",
        mode="codemix",
        language_code="unknown",
    )
    print(clip["text"], "\n ->", heard.transcript)
    assert heard.language_code == language
    text = heard.transcript.lower().replace(" ", "")
    assert any(form in text for form in ("i<n-1", "ilessthannminus1", "ilessthann-1")), heard.transcript
