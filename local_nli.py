"""Offline-only inference. Download artifacts explicitly with python local_nli.py."""
import hashlib
import math
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock
from urllib.request import urlopen

REVISION = "b95119ce93d3e065de6214e38cd4a97b0f2f2c6d"
MODEL = "cross-encoder/nli-MiniLM2-L6-H768"
FILES = {
    "tokenizer.json": "82139106e603ee4e1d5bc99d056ccbed5a92bc24848b1b5a7137c26e00d0dbf6",
    "onnx/model_quint8_avx2.onnx": "44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7",
}
LABELS = ("CONTRADICTED", "SUPPORTED", "INSUFFICIENT EVIDENCE")
LOCK = Lock()


def directory():
    return Path(os.getenv("EVIDENCEGUARD_NLI_DIR") or Path(__file__).parent / ".nli")


def checked(path, checksum):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
            raise ValueError("Unexpected model checksum")
    return path


def download():
    directory().mkdir(parents=True, exist_ok=True)
    for name, checksum in FILES.items():
        target = directory() / Path(name).name
        if target.exists():
            checked(target, checksum)
            continue
        temp = target.with_suffix(".partial")
        with urlopen(f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}", timeout=120) as src:
            with temp.open("wb") as out:
                while chunk := src.read(1024 * 1024):
                    out.write(chunk)
        checked(temp, checksum).replace(target)


@lru_cache(maxsize=1)
def load(root):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tok, weights = [checked(root / Path(k).name, v) for k, v in FILES.items()]
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(str(weights), options, providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(tok))
    tokenizer.no_truncation()
    return tokenizer, session


def predict(source, claim):
    import numpy as np

    with LOCK:
        tokenizer, session = load(directory())
        pair = tokenizer.encode(source, claim)
        if len(pair.ids) > 512:
            raise ValueError("Pair too long for NLI")
        logits = session.run(None, {"input_ids": np.array([pair.ids], dtype=np.int64),
                                    "attention_mask": np.array([pair.attention_mask], dtype=np.int64)})[0][0]
    weights = [math.exp(float(x - max(logits))) for x in logits]
    if not all(map(math.isfinite, weights)):
        raise ValueError("Invalid NLI score")
    return dict(zip(LABELS, [round(x / sum(weights), 6) for x in weights]))


if __name__ == "__main__":
    download()
    print(predict("The book is red.", "The book is blue."))
