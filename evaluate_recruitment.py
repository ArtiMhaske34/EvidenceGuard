"""Controlled comparisons of lexical ranking and source-linked evidence."""
import json
from math import log2
from pathlib import Path

from recruitment import DEMO, DEMO_JOB, Profile, rank_profiles

CASES = (
    ("cloud", DEMO_JOB, tuple(Profile(**row) for row in DEMO), {"A": 1, "B": 3, "C": 0}),
    ("observability", "Required:\nGrafana", (
        Profile("A", "Skills\nGrafana"),
        Profile("B", "Work experience\nConfigured production Grafana dashboards for incident response."),
        Profile("C", "Projects\nCurrently learning Grafana."),
    ), {"A": 1, "B": 3, "C": 0}),
    ("required-vs-preferred", "Required:\nSQL\nPreferred:\nPython", (
        Profile("A", "Skills\nSQL\nProjects\nWrote a Python script."),
        Profile("B", "Projects\nBuilt a SQL reporting pipeline."),
        Profile("C", "Skills\nPython"),
    ), {"A": 1, "B": 3, "C": 0}),
    ("contradiction", "Required:\nKafka", (
        Profile("A", "Skills\nKafka\nProjects\nDid not use Kafka."),
        Profile("B", "Projects\nIntegrated Kafka into a lab service."),
        Profile("C", "Projects\nCurrently learning Kafka."),
    ), {"A": 0, "B": 3, "C": 0}),
)


def ndcg(ids, grades):
    def dcg(values):
        return sum((2**grade-1)/log2(rank+2) for rank,grade in enumerate(values))
    return dcg([grades[key] for key in ids[:3]])/dcg(sorted(grades.values(),reverse=True)[:3])


def run():
    methods = {}
    for method in ("lexical", "semantic", "hybrid", "evidence"):
        rows = []
        for label, job, profiles, grades in CASES:
            report = rank_profiles(job, profiles, method)
            order = [r["id"] for r in report["candidates"]]
            rows.append({"case":label, "effective_method":report["method"], "order":order,
                         "grades":grades, "ndcg_at_3":ndcg(order,grades),
                         "top1_documented":grades[order[0]] == 3})
        methods[method] = {"cases":rows, "mean_ndcg_at_3":sum(r["ndcg_at_3"] for r in rows)/len(rows),
                           "documented_top1":sum(r["top1_documented"] for r in rows)}
    return {"dataset":"controlled synthetic examples with author-assigned grades",
            "note":"Case grades encode documented technical relevance. They are provisional and do not predict hiring outcomes.",
            "methods":methods}


if __name__ == "__main__":
    output = json.dumps(run(), indent=2)+"\n"
    from report_paths import rerun
    destination = rerun(Path(__file__).with_name("evaluation").joinpath("unified-ranking.json"))
    destination.write_text(output,encoding="utf-8")
    print(output)
