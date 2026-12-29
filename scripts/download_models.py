"""Downloads the speech and sentence models once, into .local/models (about 720 MB)."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.config import get_settings  # noqa: E402
from app.ml import classifier, speech  # noqa: E402

REPOSITORY = "istupakov/parakeet-tdt-0.6b-v2-onnx"
REVISION = "13288b36e8b7a7e90d46f10cae60d9c5ec7b1d45"

settings = get_settings()
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
target = settings.model_dir / speech.SPEECH_MODEL
done = settings.model_dir / f".{target.name}-{classifier.EMBEDDER.split('/')[-1]}"
if not done.exists():
    print("> Downloading the speech and sentence models (about 720 MB, only once)", flush=True)
    from huggingface_hub import snapshot_download

    snapshot_download(
        REPOSITORY, revision=REVISION, local_dir=target, allow_patterns=["*.int8.onnx", "vocab.txt", "config.json"]
    )
    classifier.embed(["ready"])
    done.touch()  # only written when both downloads are complete
