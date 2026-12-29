"""Speech to text with NVIDIA Parakeet, on this machine. Audio is never written to disk.

The choice of the model and of `prepare` was measured on recordings of children, see docs/MODELS.md.
"""

import io
import math
import threading
from dataclasses import dataclass
from functools import lru_cache

import av
import numpy as np

from app.config import get_settings

RATE = 16_000
MAX_SECONDS = 180
SPEECH_MODEL = "parakeet-tdt-0.6b-v2-int8"  # folder in the model directory
QUIETEST = 0.003  # peak level under which a recording holds nothing but the noise of the microphone
UNREADABLE = "This recording could not be read. Please record the answer again."
SILENT = "No speech was heard. Please move closer to the microphone and try again."


class SpeechError(Exception):
    """The recording could not be used. The message is shown to the user."""


@dataclass(frozen=True)
class Transcript:
    text: str
    confidence: float
    seconds: float


@lru_cache(maxsize=1)
def _model():
    import onnx_asr
    import onnxruntime

    settings = get_settings()
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = settings.cpu_threads
    return onnx_asr.load_model(
        "nemo-parakeet-tdt-0.6b-v2",
        settings.model_dir / SPEECH_MODEL,
        quantization="int8",
        sess_options=options,
        providers=["CPUExecutionProvider"],
    ).with_timestamps()


_lock = threading.Lock()  # one recording at a time, so that a laptop stays responsive


def warm_up() -> None:
    _model()


def decode(audio: bytes) -> np.ndarray:
    """Any browser recording (WebM, MP4, WAV) as 16 kHz mono samples."""
    try:
        with av.open(io.BytesIO(audio)) as container:
            if not container.streams.audio:
                raise SpeechError(UNREADABLE)
            resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
            chunks, samples = [], 0
            for frame in container.decode(audio=0):
                for part in resampler.resample(frame):
                    chunks.append(part.to_ndarray().reshape(-1))
                    samples += len(chunks[-1])
                if samples > MAX_SECONDS * RATE:
                    raise SpeechError("This recording is longer than three minutes. Please record a shorter answer.")
            chunks += [part.to_ndarray().reshape(-1) for part in resampler.resample(None)]
    except av.FFmpegError as error:
        raise SpeechError(UNREADABLE) from error
    if not chunks:
        raise SpeechError(UNREADABLE)
    return np.concatenate(chunks).astype(np.float32) / 32768


def prepare(samples: np.ndarray) -> list[np.ndarray]:
    """Children speak softly, and the first or last word often touches the edge of the recording.

    The same loudness for everyone and half a second of silence on both sides avoid about a fifth of the mistakes.
    """
    peak = float(np.percentile(np.abs(samples), 99.9))
    if peak < QUIETEST:
        raise SpeechError(SILENT)
    level = np.clip(samples * (0.7 / peak), -1, 1).astype(np.float32)
    return [np.pad(part, RATE // 2) for part in split(level)]


def split(samples: np.ndarray) -> list[np.ndarray]:
    """Cuts a long recording at the quietest moment of every 12 to 20 seconds. The model slows down on long input."""
    shortest, longest, window = 12 * RATE, 20 * RATE, RATE // 5
    parts = []
    while len(samples) > longest:
        loudness = np.convolve(samples[shortest:longest] ** 2, np.ones(window), mode="valid")
        cut = shortest + int(loudness.argmin()) + window // 2
        parts.append(samples[:cut])
        samples = samples[cut:]
    return [*parts, samples]


def transcribe(audio: bytes) -> Transcript:
    samples = decode(audio)
    parts = prepare(samples)
    with _lock:
        heard = [_model().recognize(part, sample_rate=RATE) for part in parts]
    text = " ".join(part.text.strip() for part in heard).strip()
    if not any(c.isalnum() for c in text):
        raise SpeechError(SILENT)
    certainty = [value for part in heard for value in part.logprobs]
    confidence = math.exp(sum(certainty) / len(certainty))
    return Transcript(text=text, confidence=round(min(1.0, confidence), 3), seconds=round(len(samples) / RATE, 1))
