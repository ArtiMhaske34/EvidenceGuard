"""One live call per author-written frozen draft. Keep the checkpoint private."""
import csv
import hashlib
import json
import os
from pathlib import Path
from fixed_draft_gemini import compare
from evidenceguard import configured_model

ROOT = Path(__file__).parent / 'evaluation'
DIGEST = "5b686495dfe03006cb8d632ae43eae6c85899281bf8256a0a1562b5338c87be4"


def frozen():
    path = ROOT / 'frozen-v5.tsv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Frozen inputs changed")
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


if __name__ == "__main__":
    if not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("Set GEMINI_API_KEY in the process environment")
    os.environ["EVIDENCEGUARD_RETRIES"] = "0"
    cases = frozen()
    with (ROOT / 'live-v5.jsonl').open("x", encoding="utf8") as out:
        def checkpoint(row):
            model = row["gemini"]
            call = model["provider"]
            model.update(model=configured_model(), digest=DIGEST)
            print(json.dumps(model), file=out, flush=True)
            print(model["id"], call.get("http_status", call.get("error", call["status"])), flush=True)
        compare(cases, configured_model(), interval=5, checkpoint=checkpoint)
