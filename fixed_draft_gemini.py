"""Compare real Gemini review to local rules on the same synthetic drafts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from time import perf_counter, sleep

from evaluate import ROOT, metrics, run
from evidenceguard import (PROMPT_VERSION, configured_model, VERIFIER_VERSION, evidence_profile,
                           gemini_claim_response, validate_claims, verify)


def compare(cases, model, provider=gemini_claim_response, *, interval=0, checkpoint=None):
    arms = {"local": [], "gemini": [], "guarded": []}
    for index, case in enumerate(cases):
        if index and interval:
            sleep(interval)
        draft = case["draft"]
        profile = evidence_profile("Projects\n" + case["source"])
        source = profile[0]
        started = perf_counter()
        local = verify(draft, profile, source.id)["verdict"]
        local_ms = (perf_counter() - started)*1000
        started = perf_counter()
        provider_result = {"status": "failed"}
        model_verdict = "UNCERTAIN"
        validated = []
        try:
            raw, usage, version = provider(draft, [{"id": source.id, "quote": source.quote,
                                                   "category": source.category}], model=model)
            provider_result.update({"usage": usage, "model_version": version})
            claims = validate_claims(raw, draft, {source.id: source})
            validated = [dict(claim) for claim in claims]
            model_verdict = next((verdict for verdict in (
                "CONTRADICTED", "INSUFFICIENT EVIDENCE", "UNCERTAIN"
            ) if any(claim["verdict"] == verdict for claim in claims)), "SUPPORTED")
            provider_result.update(status="validated", claims=claims)
        except (ValueError, OSError, TypeError, IndexError, KeyError) as error:
            provider_result["error"] = type(error).__name__
            if getattr(error, "code", None):
                provider_result["http_status"] = error.code
        model_ms = (perf_counter() - started)*1000
        started = perf_counter()
        guarded_result = verify(draft, profile, source.id, allow_model=True,
                                provider=lambda *_: validated)
        use_model = guarded_result["mode"] == "model"
        guarded_ms = (perf_counter() - started)*1000 + (model_ms if use_model else 0)
        row = {key: case[key] for key in ("id", "source", "draft", "expected", "category")}
        arms["local"].append(dict(row, actual=local, latency_ms=local_ms))
        arms["gemini"].append(dict(row, actual=model_verdict, latency_ms=model_ms, provider=provider_result))
        arms["guarded"].append(dict(row, actual=guarded_result["verdict"], latency_ms=guarded_ms,
                                   provider_required=use_model))
        if checkpoint:
            checkpoint({name: arm[-1] for name, arm in arms.items()})
    summaries = {}
    calls = [row["provider"] for row in arms["gemini"]]
    for name, rows in arms.items():
        used = calls if name == "gemini" else [call for call,row in zip(calls, rows)
                                               if row.get("provider_required")]
        summary = metrics(rows)
        summary.update(network_calls=len(used), successful_calls=sum(c["status"] == "validated" for c in used),
                       provider_tokens=sum(c.get("usage", {}).get("totalTokenCount", 0) for c in used),
                       provider_cost=None)
        summaries[name] = summary
    return {"model": model, "prompt_version": PROMPT_VERSION,
            "verifier_version": VERIFIER_VERSION, "summary": summaries, "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("development", "heldout"), default="heldout")
    parser.add_argument("--limit", type=int, choices=range(1,31), default=30, metavar="1-30")
    parser.add_argument("--interval", type=int, default=5, choices=range(61), metavar="0-60")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    model = configured_model()
    if args.output.suffix.lower() != ".json":
        parser.error("Choose a new .json output file. The matching .jsonl stores each completed case.")
    if args.output.with_suffix(".jsonl").exists():
        parser.error("A checkpoint already exists. Choose a new output name.")
    if not os.getenv("GEMINI_API_KEY"):
        parser.error("Configure GEMINI_API_KEY in the process environment.")
    os.environ["EVIDENCEGUARD_RETRIES"] = "0"
    started = datetime.now(timezone.utc).isoformat()
    with args.output.open("x", encoding="utf-8") as output, \
            args.output.with_suffix(".jsonl").open("x", encoding="utf-8") as log:
        def save(row):
            print(json.dumps(row), file=log, flush=True)
            print(row["gemini"]["id"], row["gemini"]["provider"]["status"], flush=True)

        result = compare(run(args.split)["cases"][:args.limit], model, interval=args.interval, checkpoint=save)
        result.update(started_utc=started, finished_utc=datetime.now(timezone.utc).isoformat(),
                      interval_seconds=args.interval, retries=0)
        result.update(split=args.split, data_sha256=hashlib.sha256((ROOT/f"{args.split}.tsv").read_bytes()).hexdigest(),
                      labels="author-labelled synthetic")
        json.dump(result, output, indent=2)
        output.write("\n")
    print(json.dumps(result["summary"], indent=2))
    if not result["summary"]["gemini"]["successful_calls"]:
        raise SystemExit("No validated Gemini responses. The output records failed calls, not a Gemini measurement.")


if __name__ == "__main__":
    main()
