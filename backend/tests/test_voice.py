import io
import math
import struct
import wave
from types import SimpleNamespace

import av
import httpx
import pytest
from fastapi.testclient import TestClient
from sarvamai.core.api_error import ApiError

from app import audio
from app.main import app, get_transcriber
from app.transcription import KEYTERMS, Transcriber

URL = "/api/v1/transcriptions"
WRONG_LOGIC = "Max-ని 0-తో start చేసి, a[i] max కంటే చిన్నది అయితే update చేస్తాను."


def tone(seconds=1.0, amplitude=8000, rate=16000, channels=1) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        for n in range(int(seconds * rate)):
            value = int(amplitude * math.sin(2 * math.pi * 300 * n / rate))
            out.writeframesraw(struct.pack("<h", value) * channels)
    return buffer.getvalue()


def convert(wav: bytes, container: str, codec: str) -> bytes:
    """Re-encode the way browsers do: Opus in WebM or OGG, AAC in MP4."""
    out = io.BytesIO()
    with av.open(io.BytesIO(wav)) as source, av.open(out, "w", format=container) as target:
        stream = target.add_stream(codec, rate=48000)
        stream.layout = "mono"
        resampler = av.AudioResampler("s16" if codec == "libopus" else "fltp", "mono", 48000)
        fifo = av.AudioFifo()
        for frame in source.decode(audio=0):
            for piece in resampler.resample(frame):
                piece.pts = None
                fifo.write(piece)
        size = stream.codec_context.frame_size or 960
        while (piece := fifo.read(size)) or (piece := fifo.read(0, partial=True)):
            target.mux(stream.encode(piece))
        target.mux(stream.encode(None))
    return out.getvalue()


def reply(transcript=WRONG_LOGIC, language="te-IN", probability=1.0):
    return SimpleNamespace(
        transcript=transcript,
        language_code=language,
        language_probability=probability,
        request_id="req-1",
    )


class FakeSaaras:
    def __init__(self, result):
        self.result = result
        self.calls = []
        self.speech_to_text = self

    def transcribe(self, **kwargs):
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture
def voice():
    def build(result=None):
        fake = FakeSaaras(result or reply())
        app.dependency_overrides[get_transcriber] = lambda: Transcriber(fake, "saaras:v4")
        return TestClient(app), fake

    yield build
    app.dependency_overrides.clear()


def post(client, data, kind="audio/wav", language=None):
    params = {"language": language} if language else {}
    return client.post(URL, content=data, headers={"Content-Type": kind}, params=params)


def test_transcript_is_returned_unchanged_for_review(voice):
    client, fake = voice()
    response = post(client, tone(), language="te-IN")
    assert response.status_code == 200
    body = response.json()
    assert body["transcript"] == WRONG_LOGIC  # the mistake is not touched
    assert (body["language_code"], body["warnings"]) == ("te-IN", [])
    assert body["duration_seconds"] == pytest.approx(1.0, abs=0.05)
    assert response.headers["cache-control"] == "no-store"
    call = fake.calls[0]
    assert (call["model"], call["mode"]) == ("saaras:v4", "codemix")
    assert call["language_code"] == "unknown"


def test_transcription_never_starts_intent_extraction(voice):
    client, _ = voice()
    assert "intended_algorithm" not in post(client, tone()).json()


def test_edited_transcript_is_what_intent_extraction_receives(api, partial_output):
    client, fake = api(partial_output)
    client.post("/api/v1/intent", json={"explanation": "corrected by the student"})
    assert "corrected by the student" in fake.calls[0]["messages"][1]["content"]


@pytest.mark.parametrize(
    ("container", "codec", "kind"),
    [
        ("webm", "libopus", "audio/webm;codecs=opus"),
        ("ogg", "libopus", "audio/ogg; codecs=opus"),
        ("ipod", "aac", "audio/mp4"),
        ("mp4", "aac", "video/mp4"),
    ],
)
def test_browser_formats_are_sent_as_16khz_mono_wav(voice, container, codec, kind):
    client, fake = voice()
    response = post(client, convert(tone(1.0, rate=48000), container, codec), kind)
    assert response.status_code == 200, response.text
    name, data, sent_kind = fake.calls[0]["file"]
    assert sent_kind == "audio/wav"
    with wave.open(io.BytesIO(data)) as sent:
        assert (sent.getframerate(), sent.getnchannels()) == (16000, 1)
        assert sent.getnframes() / 16000 == pytest.approx(1.0, abs=0.1)


@pytest.mark.parametrize(
    ("data", "kind", "status", "code"),
    [
        (b"", "audio/wav", 422, "invalid_audio"),
        (b"not audio", "audio/webm", 422, "invalid_audio"),
        (tone(), "audio/webm", 422, "invalid_audio"),
        (tone(), "text/plain", 415, "unsupported_format"),
        (tone(), "application/x-mpegurl", 415, "unsupported_format"),
        (tone(0.2), "audio/wav", 422, "too_short"),
        (tone(amplitude=0), "audio/wav", 422, "no_speech"),
        (tone(amplitude=40), "audio/wav", 422, "no_speech"),
        (tone(30.5), "audio/wav", 413, "too_long"),
        (b"x" * (audio.MAX_BYTES + 1), "audio/wav", 413, "too_large"),
    ],
    ids=["empty", "garbage", "mislabelled", "text", "playlist", "short", "silent", "hiss", "long", "large"],
)
def test_bad_audio_is_rejected_before_calling_sarvam(voice, data, kind, status, code):
    client, fake = voice()
    response = post(client, data, kind)
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert fake.calls == []


def test_full_length_recording_is_accepted(voice):
    client, _ = voice()
    assert post(client, tone(29.9)).status_code == 200


def test_quiet_speech_is_not_treated_as_silence(voice):
    client, _ = voice()
    assert post(client, tone(amplitude=300)).status_code == 200


@pytest.mark.parametrize(
    ("result", "code"),
    [
        (reply("", None, None), "no_speech"),
        (reply("  "), "no_speech"),
        # Returned by the real API for a silent file when key terms were set.
        (reply("அதே மாதிரி a of i.", "ta-IN", 0.121), "unclear_speech"),
    ],
)
def test_missing_or_invented_speech_is_rejected(voice, result, code):
    client, _ = voice(result)
    response = post(client, tone())
    assert (response.status_code, response.json()["code"]) == (422, code)


def test_warnings_ask_for_a_careful_check(voice):
    client, _ = voice(reply(language="ta-IN", probability=0.6))
    assert post(client, tone(), language="te-IN").json()["warnings"] == [
        "language_mismatch", "check_carefully",
    ]


def test_unknown_language_is_rejected(voice):
    client, fake = voice()
    assert post(client, tone(), language="fr-FR").status_code == 422
    assert fake.calls == []


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (ApiError(status_code=400, body="secret-detail"), 422),
        (ApiError(status_code=402, body="secret-detail"), 503),
        (ApiError(status_code=403, body="secret-detail"), 503),
        (ApiError(status_code=429, body="secret-detail"), 429),
        (ApiError(status_code=503, body="secret-detail"), 502),
        (httpx.ReadTimeout("secret-detail"), 504),
        (httpx.ConnectError("secret-detail"), 502),
    ],
)
def test_speech_failures_are_mapped_without_leaking(voice, caplog, error, status):
    client, _ = voice(error)
    response = post(client, tone())
    assert response.status_code == status
    assert "secret-detail" not in response.text + caplog.text


def test_a_refused_recording_leaves_its_reason_in_the_log_and_nothing_else(voice, caplog):
    client, _ = voice(reply("రహస్యం", "te-IN", 0.1))
    refused = client.post(URL, content=tone(), headers={"Content-Type": "audio/wav"})
    assert refused.json()["code"] == "unclear_speech"
    assert "Recording refused: unclear_speech, wav, 32044 bytes, 1.0 s" in caplog.text
    assert "రహస్యం" not in caplog.text

    client.post(URL, content=tone(0.2), headers={"Content-Type": "audio/wav"})
    assert "Recording refused: too_short, wav" in caplog.text


def test_recording_is_never_written_to_disk(voice, monkeypatch):
    import tempfile

    def refuse(*args, **kwargs):
        raise AssertionError("a temporary file was opened")

    for name in ("SpooledTemporaryFile", "NamedTemporaryFile", "TemporaryFile", "mkstemp"):
        monkeypatch.setattr(tempfile, name, refuse)
    client, _ = voice()
    assert post(client, tone(20, rate=48000)).status_code == 200


def test_keyterms_do_not_favour_an_answer():
    words = {word for term in KEYTERMS for word in term.lower().split()}
    assert not words & {"greater", "larger", "bigger", "smaller", "less", "than", "equal"}
    assert {"max", "min"} <= words
    # Each index the problems use, so that none of them is heard as another.
    assert {"a of i", "a of j", "a of mid"} <= set(KEYTERMS)


def test_a_recording_of_exactly_4_mb_is_accepted():
    """The largest upload that is allowed must work, not only be allowed."""
    heard = []

    class Client:
        class speech_to_text:
            @staticmethod
            def transcribe(**kwargs):
                heard.append(kwargs)
                return reply()

    app.dependency_overrides[get_transcriber] = lambda: Transcriber(Client, "saaras:v4")
    try:
        loud = bytes(range(256)) * 64
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setnchannels(2)
            out.setsampwidth(2)
            out.setframerate(48000)
            out.writeframes((loud * 256)[: audio.MAX_BYTES - 44])
        data = buffer.getvalue()
        assert len(data) == audio.MAX_BYTES < 4_500_000
        http = TestClient(app)
        sent = http.post(URL, content=data, headers={"content-type": "audio/wav"})
        assert sent.status_code == 200, sent.text
        assert len(heard) == 1
        over = http.post(URL, content=data + b"x", headers={"content-type": "audio/wav"})
        assert (over.status_code, over.json()["code"]) == (413, "too_large")
        assert "4 MB" in over.json()["detail"]
    finally:
        app.dependency_overrides.clear()
