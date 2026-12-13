"""Export the expanded catalog, blind review packet and reproducible evaluation."""
import argparse
import csv
import json
from pathlib import Path
from random import Random
from statistics import mean
from time import perf_counter

from core.benchmark_dataset import VERSION, expanded, review_packet
from core.dataset import export_records
from core.evaluation import evaluate, reviewed_judgments
from core.matching import local_model
from core.onboarding import onboarding

WEIGHTS = (.55, .20, .20, .05)


def paired_interval(results, metric, iterations=2000):
    if iterations < 1:
        raise ValueError("Bootstrap needs at least one iteration.")
    fixed = {r["candidate"]: r[metric] for r in results if r["strategy"] == "fixed"}
    adaptive = {r["candidate"]: r[metric] for r in results if r["strategy"] == "adaptive"}
    pairs = [adaptive[k]-fixed[k] for k in sorted(fixed.keys() & adaptive.keys())]
    if not pairs:
        return None
    rng = Random(5021)
    samples = sorted(mean(rng.choices(pairs,k=len(pairs))) for _ in range(iterations))
    return {"mean_difference": mean(pairs),
            "synthetic_bootstrap_95": [samples[int(.025*(iterations-1))],
                                      samples[int(.975*(iterations-1))]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reviewed-csv", type=Path)
    parser.add_argument("--require-semantic", action="store_true")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    candidates, jobs, labels = expanded()
    for filename, records in [("candidates.json", candidates), ("jobs.json", jobs)]:
        (args.out/filename).write_text(export_records(records), encoding="utf-8")
    packet = review_packet(candidates,jobs)
    with (args.out/"blind_review.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(packet[0]))
        writer.writeheader()
        writer.writerows(packet)
    source = "provisional synthetic scenario grades"
    if args.reviewed_csv:
        with args.reviewed_csv.open(encoding="utf-8-sig", newline="") as file:
            labels = reviewed_judgments(csv.DictReader(file))
        source = "user-supplied reviewer agreement"
    else:
        (args.out/"provisional_labels.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")

    started = perf_counter()
    model = local_model()
    if args.require_semantic and model is None:
        parser.error("The local model could not load. Check the model path and native runtime.")
    print(f"Local model: {type(model).__name__ if model else 'unavailable'}", flush=True)
    result = evaluate(candidates, jobs, labels, args.k, VERSION, judgment_source=source)
    if args.require_semantic and any(r["pipeline"] == "semantic" and r["status"] != "Measured"
                                     for r in result["summary"]):
        parser.error("The semantic pipeline did not complete.")
    result["benchmark_wall_seconds"] = perf_counter() - started
    result["model_runtime"] = type(model).__name__ if model else None
    # Hold out the last two narrative variants of each domain from the UI demo and policy selection.
    heldout = [c for i,c in enumerate(candidates) if i%50 >= 30]
    replay = onboarding(heldout, jobs, WEIGHTS, args.k)
    replay["cohort"] = "last two scenario variants per domain"
    replay["paired_questions"] = paired_interval(replay["results"], "questions")
    replay["paired_exact"] = paired_interval(replay["results"], "exact_top_k")
    result["onboarding"] = replay
    path = args.out/"experiment.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"summary": result["summary"], "onboarding": replay["summary"],
                      "paired_questions": replay["paired_questions"], "paired_exact": replay["paired_exact"]},
                     indent=2))


if __name__ == "__main__":
    main()
