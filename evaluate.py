"""Run fixed-draft synthetic verification evaluation without provider calls."""
import argparse
import csv
import json
import math
import statistics
import time
from pathlib import Path

from evidenceguard import evidence_profile, verify


ROOT = Path(__file__).resolve().parent / "evaluation"
FLAGGED = {"CONTRADICTED", "INSUFFICIENT EVIDENCE"}


def rate(numerator, denominator):
    return {"value": numerator / denominator if denominator else None,
            "numerator": numerator, "denominator": denominator}


def wilson95(numerator, denominator):
    if not denominator:
        return None
    z = 1.95996398454
    p = numerator / denominator
    scale = 1 + z * z / denominator
    center = (p + z * z / (2 * denominator)) / scale
    radius = z * math.sqrt(p * (1 - p) / denominator + z * z / (4 * denominator ** 2)) / scale
    return [max(0, center - radius), min(1, center + radius)]


def metrics(rows):
    counts = dict(tp=0, fp=0, fn=0, tn=0, unsafe=0, false_block=0, abstain=0)
    for item in rows:
        unsafe = item["expected"] in FLAGGED
        flagged = item["actual"] in FLAGGED
        counts["tp" if unsafe and flagged else "fn" if unsafe else "fp" if flagged else "tn"] += 1
        counts["unsafe"] += unsafe and item["actual"] == "SUPPORTED"
        counts["false_block"] += not unsafe and item["actual"] != "SUPPORTED"
        counts["abstain"] += item["actual"] == "UNCERTAIN"
    tp, fp, fn, tn = (counts[key] for key in ("tp", "fp", "fn", "tn"))
    latencies = sorted(item["latency_ms"] for item in rows)
    return dict(
        cases=len(rows), counts=counts, precision=rate(tp, tp + fp), recall=rate(tp, tp + fn),
        f1=rate(2 * tp, 2 * tp + fp + fn), unsafe_acceptance=rate(counts["unsafe"], tp + fn),
        false_block=rate(counts["false_block"], fp + tn), abstention=rate(counts["abstain"], len(rows)),
        exact_verdict=rate(sum(item["expected"] == item["actual"] for item in rows), len(rows)),
        binomial_wilson95=dict(precision=wilson95(tp, tp + fp), recall=wilson95(tp, tp + fn),
                              unsafe_acceptance=wilson95(counts["unsafe"], tp + fn),
                              false_block=wilson95(counts["false_block"], fp + tn)),
        median_ms=statistics.median(latencies) if latencies else None,
        p95_ms=latencies[math.ceil(len(latencies) * .95) - 1] if latencies else None,
        network_calls=0, provider_tokens=0, provider_cost=0,
    )


def run(split):
    with (ROOT / f"{split}.tsv").open(encoding="utf-8-sig", newline="") as stream:
        cases = list(csv.DictReader(stream, delimiter="\t"))
    rows = []
    for case in cases:
        start = time.perf_counter()
        profile = evidence_profile("Projects\n" + case["source"])
        result = verify(case["draft"], profile, "E2")
        rows.append(dict(case, actual=result["verdict"], reason=result["reason"],
                         latency_ms=(time.perf_counter() - start) * 1000))
    return dict(split=split, method="local fixed-draft verification", metrics=metrics(rows), cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("development", "heldout"), required=True)
    args = parser.parse_args()
    report = run(args.split)
    from report_paths import rerun
    destination = rerun((ROOT / f"{args.split}.results.json"))
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["metrics"], indent=2))
