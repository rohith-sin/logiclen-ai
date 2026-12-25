"""Checks a browser recording and converts it to the audio Saaras handles best.

Everything happens in memory. Nothing is written to disk.
"""

import array
import io
import math
import wave
from dataclasses import dataclass

import av

from .errors import ServiceError

MAX_BYTES = 4 * 1024 * 1024  # the host refuses more than 4.5 MB; 30 s of WebM is under 1 MB
MAX_SECONDS = 30.0  # limit of the Saaras REST API
MIN_SECONDS = 0.5
SAMPLE_RATE = 16_000
SILENCE_RMS = 50  # of 32767, in the loudest 100 ms; quiet speech is well above it

# Content type -> FFmpeg demuxer. Fixing the demuxer stops an upload from being
# read as a playlist or another format that can refer to other files.
_DEMUXERS = {
    "audio/webm": "matroska",
    "video/webm": "matroska",
    "audio/ogg": "ogg",
    "audio/mp4": "mov",
    "video/mp4": "mov",
    "audio/x-m4a": "mov",
    "audio/m4a": "mov",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/wav": "wav",
    "audio/wave": "wav",
    "audio/x-wav": "wav",
}


@dataclass(frozen=True)
class PreparedAudio:
    wav: bytes
    duration_seconds: float


def demuxer_for(content_type: str | None) -> str:
    base = (content_type or "").split(";")[0].strip().lower()
    if base not in _DEMUXERS:
        raise ServiceError(
            415, "Use a WebM, OGG, MP4, MP3 or WAV recording.", "unsupported_format"
        )
    return _DEMUXERS[base]


def _decode(data: bytes, demuxer: str) -> bytes:
    pcm = bytearray()
    limit = int(MAX_SECONDS * SAMPLE_RATE) * 2
    with av.open(io.BytesIO(data), format=demuxer) as container:
        if not container.streams.audio:
            raise ServiceError(422, "The recording has no sound track.", "invalid_audio")
        resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)

        def add(frame) -> None:
            for out in resampler.resample(frame):
                pcm.extend(bytes(out.planes[0])[: out.samples * 2])
            if len(pcm) > limit:
                raise ServiceError(
                    413, f"Keep the recording under {MAX_SECONDS:.0f} seconds.", "too_long"
                )

        for frame in container.decode(container.streams.audio[0]):
            add(frame)
        add(None)  # flush
    return bytes(pcm)


def _loudest_rms(pcm: bytes) -> float:
    samples = array.array("h", pcm)
    window = SAMPLE_RATE // 10
    return max(
        math.sqrt(sum(s * s for s in chunk) / len(chunk))
        for start in range(0, len(samples), window)
        if (chunk := samples[start : start + window])
    )


def prepare_audio(data: bytes, demuxer: str) -> PreparedAudio:
    if not data:
        raise ServiceError(422, "The recording is empty.", "invalid_audio")
    try:
        pcm = _decode(data, demuxer)
    except (av.error.FFmpegError, ValueError, IndexError) as error:
        raise ServiceError(
            422, "The recording could not be read. Record it again.", "invalid_audio"
        ) from error

    duration = len(pcm) / 2 / SAMPLE_RATE
    if duration < MIN_SECONDS:
        raise ServiceError(422, "The recording is too short.", "too_short")
    if _loudest_rms(pcm) < SILENCE_RMS:
        raise ServiceError(
            422, "No sound was recorded. Check your microphone.", "no_speech"
        )

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(pcm)
    return PreparedAudio(buffer.getvalue(), round(duration, 2))
