"""Validate two independently completed copies without publishing reviewer identities."""
import csv
import json
from collections import Counter
from pathlib import Path
import sys


def rows(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as stream:
        result = {}
        for row in csv.DictReader(stream):
            key = row["job"], row["candidate"]
            if key in result:
                raise ValueError("Duplicate pair")
            result[key] = row
        return result


def compare(packet, first, second):
    if not packet or packet.keys() != first.keys() or packet.keys() != second.keys():
        raise ValueError("Use two complete copies of the same packet")
    identities = set()
    for copy in (first, second):
        names = {r["reviewer"].strip().casefold() for r in copy.values()}
        if len(names)!=1 or not all(names) or names & identities:
            raise ValueError("Provide distinct reviewer IDs")
        identities.update(names)
        for key, row in copy.items():
            if any(row[k]!=packet[key][k] for k in ("title","description","criteria","resume")):
                raise ValueError("Source material changed")
            if row["technical_grade_0_to_3"] not in ("0","1","2","3") or not row["reason"].strip():
                raise ValueError("Provide an integer grade and rationale for each pair")
    counts = Counter()
    disputes = []
    for key in packet:
        a, b = (copy[key]["technical_grade_0_to_3"] for copy in (first,second))
        if a == b:
            counts[a] += 1
        else:
            disputes.append(key)
    return dict(pairs=len(packet), agreement=sum(counts.values())/len(packet),
                agreed_grade_counts=dict(counts), disputed=disputes)


def evaluate_consensus(packet, first, second):
    from evaluate_scale import ndcg
    from recruitment import Profile, rank_profiles
    from statistics import mean
    report = compare(packet, first, second)
    disputed = set(report["disputed"])
    scores = []
    for job in sorted({k[0] for k in packet}):
        keys = [key for key in packet if key[0] == job]
        if any(key in disputed for key in keys):
            continue
        grades = {c:int(first[j,c]["technical_grade_0_to_3"]) for j,c in keys}
        if not any(grades.values()):
            continue
        people = [Profile(c,packet[j,c]["resume"]) for j,c in keys]
        role = packet[keys[0]]
        result = rank_profiles(role["criteria"],people,context=role["description"])
        ranked = result["candidates"]
        scores.append(dict(job=job,method=result["method"],ndcg=ndcg(list(range(len(keys))),
            [grades[r["id"]] for r in ranked],[r["score"] for r in ranked])))
    return dict(report,scored_jobs=len(scores),results=scores,
                mean_ndcg_at_5=mean(r["ndcg"] for r in scores) if scores else None)


if __name__ == "__main__":
    print(json.dumps(evaluate_consensus(*(rows(arg) for arg in sys.argv[1:])),indent=2))
