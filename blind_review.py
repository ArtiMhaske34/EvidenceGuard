"""Import independent consensus on the published reviewer-blind packet."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from evaluate import ROOT, metrics
from evidenceguard import evidence_profile, verify

PACKET = ROOT/"blind-review.v1.csv"
VERDICTS = {"SUPPORTED", "CONTRADICTED", "INSUFFICIENT EVIDENCE", "UNCERTAIN"}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def review(packet, submissions):
    source = {row["id"]: row for row in packet}
    votes = defaultdict(dict)
    for row in submissions:
        if not row["reviewer_id"].strip() and not row["verdict"].strip():
            continue
        key, reviewer, verdict = row["id"], row["reviewer_id"].strip(), row["verdict"].strip().upper()
        if (key not in source or not reviewer or verdict not in VERDICTS or
                not row["reason"].strip() or reviewer in votes[key] or
                any(row[field] != source[key][field] for field in ("source", "draft"))):
            raise ValueError(f"{key}: invalid, duplicate or altered review row.")
        votes[key][reviewer] = verdict
    rows, disputed, unclear = [], [], []
    for key, reviews in votes.items():
        labels = set(reviews.values())
        if len(reviews) < 2:
            continue
        if len(labels) != 1:
            disputed.append(key)
            continue
        expected = labels.pop()
        if expected == "UNCERTAIN":
            unclear.append(key)
            continue
        case = source[key]
        started = perf_counter()
        result = verify(case["draft"], evidence_profile("Projects\n"+case["source"]), "E2")
        rows.append(dict(id=key, expected=expected, actual=result["verdict"],
                         latency_ms=(perf_counter()-started)*1000))
    return dict(packet_cases=len(source), accepted_consensus=len(rows),
                disputed=sorted(disputed), ambiguous=sorted(unclear),
                waiting_for_second_review=sorted(key for key in source if len(votes[key]) < 2),
                metrics=metrics(rows) if rows else None, cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submissions", type=Path, nargs="+")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = review(read_csv(PACKET), [row for path in args.submissions for row in read_csv(path)])
    except (ValueError, KeyError, AttributeError) as error:
        parser.error(str(error))
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    print(f"{result['accepted_consensus']}/{result['packet_cases']} cases have usable reviewer consensus.")


if __name__ == "__main__":
    main()
