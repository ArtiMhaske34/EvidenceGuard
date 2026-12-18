"""Create a public, response-text-free report from a completed fixed-draft run."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from evaluate import ROOT, metrics, run


def summarize(raw):
    if raw["split"] != "heldout":
        raise ValueError("Expected the full heldout comparison.")
    data_hash = hashlib.sha256((ROOT/"heldout.tsv").read_bytes()).hexdigest()
    if raw["data_sha256"] != data_hash:
        raise ValueError("Dataset changed.")
    reference = run("heldout")["cases"]
    arms = raw["arms"]
    for name in ("local", "gemini", "guarded"):
        rows = arms[name]
        if len(rows) != len(reference) or any(
            row[k]!=ref[k] for row,ref in zip(rows,reference)
            for k in ("id","source","draft","expected","category")
        ):
            raise ValueError(f"Missing or mismatched cases in {name}")
        if metrics(rows)["counts"] != raw["summary"][name]["counts"]:
            raise ValueError(f"Metrics mismatch in {name}")
    valid = []
    cases = []
    outcomes = Counter()
    for local,model,guarded in zip(arms["local"],arms["gemini"],arms["guarded"]):
        call = model["provider"]
        ok = call["status"] == "validated"
        if ok:
            valid.append(model)
        elif model["actual"] != "UNCERTAIN":
            raise ValueError("Provider failure incorrectly treated as a decision.")
        outcome = "validated" if ok else ("HTTP "+str(call["http_status"]) if "http_status" in call
                                          else call.get("error","failed"))
        outcomes[outcome] += 1
        cases.append(dict(id=model["id"],category=model["category"],expected=model["expected"],
                          local=local["actual"],gemini=model["actual"] if ok else None,
                          guarded=guarded["actual"],guarded_uses_reply=guarded["provider_required"],
                          outcome=outcome,model_version=call.get("model_version"),
                          tokens=call.get("usage",{}).get("totalTokenCount"),ms=round(model["latency_ms"],2)))
    summary = raw["summary"]
    if summary["gemini"]["successful_calls"] != len(valid):
        raise ValueError("Inconsistent response count")
    validated = metrics(valid) if valid else None
    if validated:
        validated.update(network_calls=len(valid), successful_calls=len(valid),
                         provider_tokens=sum(row["tokens"] or 0 for row in cases if row["gemini"]),
                         provider_cost=None)
    return {**{k:raw[k] for k in ("model","prompt_version","verifier_version","split","data_sha256",
                                   "started_utc","finished_utc","interval_seconds","retries","labels")},
            "outcomes":dict(outcomes),"summary":summary,
            "validated_only":validated,
            "notes":["Gemini failures have null verdicts here and count as UNCERTAIN in operational metrics.",
                     "Guarded usage is a replay of the same replies. Do not add it to live usage.",
                     "Token counts reflect reported usage only. Costs are unknown.",
                     "Labels were inspected during development. These are regression results."],
            "cases":cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    result = summarize(json.loads(args.input.read_text(encoding="utf8")))
    with args.output.open("x",encoding="utf8") as stream:
        stream.write(json.dumps(result,indent=2)+"\n")
    print(result["outcomes"])
    for label,summary in {**result["summary"],"validated":result["validated_only"]}.items():
        if summary:
            print(label,summary["counts"],summary["exact_verdict"],summary["median_ms"],summary["p95_ms"],
                  summary["provider_tokens"],summary["network_calls"])
