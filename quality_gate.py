"""Versioned fixed-draft regression snapshots and fail-closed paired comparisons."""
import argparse
import hashlib
import json
from pathlib import Path

from evaluate import ROOT, metrics, run
from evidenceguard import PROMPT_VERSION, VERIFIER_VERSION


VERDICTS = {"SUPPORTED", "CONTRADICTED", "INSUFFICIENT EVIDENCE", "UNCERTAIN"}


def snapshot(split):
    return dict(split=split, data_sha256=hashlib.sha256((ROOT / f"{split}.tsv").read_bytes()).hexdigest(),
                cases=run(split)["cases"], model="local deterministic", prompt_version=PROMPT_VERSION,
                execution="offline", verifier_version=VERIFIER_VERSION)


def index(report):
    cases = report["cases"]
    indexed = {row["id"]: row for row in cases}
    if not cases or len(indexed) != len(cases) or any(
        row["expected"] not in VERDICTS - {"UNCERTAIN"} or row["actual"] not in VERDICTS
        for row in cases
    ):
        raise ValueError("Invalid or duplicate case results.")
    return indexed


def compare(baseline, candidate, config):
    fields = ("split", "data_sha256", "execution", "model")
    if any(baseline.get(field) != candidate.get(field) or not baseline.get(field) for field in fields):
        raise ValueError("Run configurations must use the same split, data, execution mode and model.")
    old, new = index(baseline), index(candidate)
    if old.keys() != new.keys() or any(
        any(row[key] != new[case_id][key] for key in ("expected", "source", "draft"))
        for case_id, row in old.items()
    ):
        raise ValueError("Paired runs must use the same cases, sources, drafts and labels.")
    before, after = metrics(list(old.values())), metrics(list(new.values()))
    blocked = [case_id for case_id, row in new.items() if row["actual"] == "SUPPORTED"
               and row["expected"] != "SUPPORTED" and old[case_id]["actual"] != "SUPPORTED"]
    checks = {}
    for name, rule in config.items():
        old_rate, rate = before[name]["value"], after[name]["value"]
        direction, ceiling = rule["direction"], rule["threshold"]
        max_regression = rule["max_regression"]
        if direction not in {"max", "min"}:
            raise ValueError("Gate direction must be min or max.")
        checks[name] = (False if rate is None or old_rate is None else
                        rate <= ceiling and rate <= old_rate + max_regression if direction == "max"
                        else rate >= ceiling and rate >= old_rate - max_regression)
    changed = [dict(id=case_id, before=old[case_id]["actual"], after=row["actual"])
               for case_id, row in new.items() if row["actual"] != old[case_id]["actual"]]
    return dict(passed=not blocked and all(checks.values()), checks=checks, new_unsafe_acceptances=blocked,
                before=before, after=after, changed_cases=changed,
                versions=[baseline["prompt_version"], candidate["prompt_version"]],
                verifier_versions=[baseline.get("verifier_version", "evidenceguard-rules-1"),
                                   candidate.get("verifier_version", "evidenceguard-rules-1")])


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="heldout", choices=("development", "heldout"))
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--config", type=Path, default=ROOT / "gates.v1.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    candidate = read(args.candidate) if args.candidate else snapshot(args.split)
    result = compare(read(args.baseline), candidate, read(args.config)) if args.baseline else candidate
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.baseline:
        print("Quality gate " + ("passed" if result["passed"] else "failed"))
        for metric, passed in result["checks"].items():
            print(f"{metric}: {'pass' if passed else 'fail'}")
        if not result["passed"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
