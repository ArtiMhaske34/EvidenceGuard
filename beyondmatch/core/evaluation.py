"""Run retrieval experiments against separately supplied technical judgments."""
from datetime import datetime, timezone
from math import ceil, log2
from pathlib import Path
from statistics import mean
from time import perf_counter
import json
from collections import defaultdict

from core.benchmark_dataset import VERSION as EXPANDED_VERSION, expanded
from core.dataset import VERSION
from core.matching import eligibility, rank

PIPELINES = ("keyword", "semantic", "hybrid", "proposed", "no eligibility", "no preferences", "no semantics")
LABELS = Path(__file__).resolve().parents[1] / "data" / "relevance_labels.json"


def metrics(ids, grades, k):
    if k <= 0:
        raise ValueError("K must be positive.")
    grades = {key: value for key, value in grades.items() if value > 0}
    scores = [grades.get(key, 0) for key in ids[:k]]
    hits = sum(score > 0 for score in scores)
    def dcg(values):
        return sum((2**value - 1) / log2(index + 2) for index, value in enumerate(values))
    ideal = dcg(sorted(grades.values(), reverse=True)[:k])
    return dict(precision=hits/k, recall=hits/max(1,len(grades)),
                ndcg=dcg(scores)/ideal if ideal else 0)


def reviewed_judgments(rows):
    """Aggregate independent ratings only when at least two reviewers agree."""
    votes = defaultdict(dict)
    for row in rows:
        reviewer = row["reviewer_id"].strip()
        grade = row["technical_grade"].strip()
        if not reviewer and not grade:
            continue
        if not reviewer or grade not in {"0", "1", "2", "3"}:
            raise ValueError("Each submitted grade needs a reviewer ID and a grade from 0 to 3.")
        key = (row["job_id"], row["candidate_id"])
        if reviewer in votes[key]:
            raise ValueError(f"Duplicate reviewer vote for {key}.")
        votes[key][reviewer] = int(grade)
    labels = defaultdict(dict)
    for (job, candidate), ratings in votes.items():
        if len(ratings) >= 2 and len(set(ratings.values())) == 1:
            labels[job][candidate] = next(iter(ratings.values()))
    return dict(labels)


def evaluate(candidates, jobs, labels, k=5, version=VERSION, *, judgment_source="provisional synthetic"):
    if k <= 0:
        raise ValueError("K must be positive.")
    if not labels or set(labels) - {j.id for j in jobs}:
        raise ValueError("Provide judgments for known job IDs.")
    candidate_ids = {c.id for c in candidates}
    for grades in labels.values():
        if not isinstance(grades, dict) or set(grades) - candidate_ids or any(
            type(grade) is not int or grade not in range(4) for grade in grades.values()
        ):
            raise ValueError("Use known candidate IDs and integer relevance grades 0–3.")
    eligibility_by_job = {
        job.id: {c.id: eligibility(c, job) for c in candidates}
        for job in jobs
    }
    summaries, details = [], []
    for pipeline in PIPELINES:
        observations, times = [], []
        unavailable = False
        for job in jobs:
            start = perf_counter()
            results = rank(job, candidates, pipeline)
            times.append((perf_counter()-start)*1000)
            if pipeline == "semantic" and not any(r["semantic_available"] for r in results):
                unavailable = True
                break
            top = results[:k]
            ids = [r["id"] for r in top]
            grades = labels.get(job.id, {})
            checks = eligibility_by_job[job.id]
            eligible_grades = {key: grade if not checks[key][0] else 0 for key, grade in grades.items()}
            relevant_eligible = {key for key, grade in eligible_grades.items() if grade > 0}
            ranked_ids = {r["id"] for r in results}
            # Condense unjudged items for relevance metrics; operational metrics use actual top K.
            judged = [r["id"] for r in results if r["id"] in grades]
            observation = {}
            if any(grades.values()):
                observation.update(metrics(judged, grades, k))
            if relevant_eligible:
                observation.update({f"eligible_{key}": value
                                    for key, value in metrics(judged, eligible_grades, k).items()})
            observation["judged@K"] = sum(key in grades for key in ids)/max(1,len(ids))
            observation["pending review@K"] = sum(bool(r["unknown"]) and not r["failures"]
                                                  for r in top)/max(1,len(top))
            observation["eligibility violations"] = sum(bool(r["failures"]) for r in top)/max(1,len(top))
            observation["preference violations"] = sum(
                r["preference"] < 1 and r["missing_preferences"] < 3 for r in top
            )/max(1,len(top))
            observation["false exclusions"] = len(relevant_eligible-ranked_ids)/max(1,len(relevant_eligible))
            observations.append(observation)
            details.extend(dict(pipeline=pipeline, job=job.id, position=i+1,
                                grade=grades.get(r["id"]), eligible_grade=eligible_grades.get(r["id"]),
                                **r) for i,r in enumerate(top))
        if unavailable:
            summaries.append({"pipeline": pipeline, "status": "Unavailable · local model absent or failed"})
            continue
        if observations:
            keys = sorted({key for row in observations for key in row})
            summaries.append(dict(pipeline=pipeline, status="Measured",
                                  technical_jobs=sum("ndcg" in row for row in observations),
                                  eligible_jobs=sum("eligible_ndcg" in row for row in observations),
                                  **{key: mean(row[key] for row in observations if key in row) for key in keys},
                                  mean_ms=mean(times), p95_ms=sorted(times)[ceil(.95*len(times))-1]))
    return dict(version=version, judgment_source=judgment_source,
                judged_pairs=sum(map(len, labels.values())),
                timestamp=datetime.now(timezone.utc).isoformat(), k=k,
                summary=summaries, results=details)


if __name__ == "__main__":
    candidates, jobs, labels = expanded()
    print(json.dumps(evaluate(candidates, jobs, labels, version=EXPANDED_VERSION), indent=2))
