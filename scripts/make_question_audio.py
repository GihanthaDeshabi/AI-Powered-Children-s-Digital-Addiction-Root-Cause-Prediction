"""Records the interview in the voices of the characters, into frontend/public/audio.

Only needed after the text of a question changes. It uses Kokoro, which is not part of the app:

    pip install kokoro-onnx soundfile
    python scripts/make_question_audio.py kokoro-v1.0.int8.onnx voices-v1.0.bin

Both files come from https://github.com/thewh1teagle/kokoro-onnx/releases
"""

import sys
from pathlib import Path

import numpy as np
import soundfile
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.questions import QUESTIONS  # noqa: E402

# Adult voices, raised in pitch to sound younger: folder -> (Kokoro voice, pitch)
VOICES = {
    "girl-1": ("af_heart", 1.12),
    "girl-2": ("af_bella", 1.14),
    "boy-1": ("am_puck", 1.3),
    "boy-2": ("am_fenrir", 1.32),
}
# The same voices as in frontend/src/components/Characters.tsx
CHARACTERS = {
    "Maya": "girl-1", "Zara": "girl-2", "Lily": "girl-2", "Amara": "girl-1",
    "Leo": "boy-1", "Arjun": "boy-2", "Omar": "boy-2", "Kai": "boy-1",
}  # fmt: skip
SPEED = {"3-5": 0.88, "6-8": 0.94, "9-12": 1.0}

kokoro = Kokoro(sys.argv[1], sys.argv[2])


def record(text: str, voice: str, speed: float, path: Path) -> None:
    name, pitch = VOICES[voice]
    # Playing faster raises the pitch, so the voice speaks slower by the same factor first.
    samples, rate = kokoro.create(text, voice=name, speed=max(0.5, speed / pitch), lang="en-us")
    samples = np.interp(np.arange(0, len(samples) - 1, pitch), np.arange(len(samples)), samples)
    path.parent.mkdir(parents=True, exist_ok=True)
    soundfile.write(path, samples / max(0.01, abs(samples).max()) * 0.85, rate)


folder = ROOT / "frontend" / "public" / "audio"
only = sys.argv[3:] or list(VOICES)
for voice in only:
    for question in QUESTIONS:
        record(question.text, voice, SPEED[question.age_group], folder / voice / f"{question.id}.mp3")
for name, voice in CHARACTERS.items():
    if voice in only:
        record(f"Hi! I'm {name}. It's so nice to meet you!", voice, 0.95, folder / "hello" / f"{name.lower()}.mp3")
print("Recorded:", ", ".join(only))
