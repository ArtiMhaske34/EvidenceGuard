"""Local-only service and preference stress checks using synthetic inputs."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
from random import Random
from statistics import mean
from time import perf_counter

from fastapi.testclient import TestClient
from beyondmatch.core.matching import Candidate, Job
from beyondmatch.core.onboarding import FIELDS, answer_choices, eligible_top, question_plan
from evaluate_workflow import PROFILES
from recruitment import catalog, synthetic_opportunities
from server import app

OUT = Path(__file__).parent/"evaluation"


def preferences():
    rng = Random(301)
    cities = ["Pune", "Mumbai", "Bengaluru", "Chennai", "Delhi", "Hyderabad"]
    stages = ["Startup", "Scale-up", "Enterprise", "Cooperative", "Nonprofit", "Agency"]
    jobs = [Job(role.id, role.title, "", (), (), (), 0, 0, rng.choice(cities), role.mode,
                rng.choice(stages)) for role,_ in catalog()[3:]]
    choices = answer_choices(jobs)
    weights = (.75,0,.25,0)
    rows = []
    for profile in PROFILES:
        data = synthetic_opportunities(profile, expanded=True)
        scores = {row["id"]:row["evidence"] for row in data["opportunities"]}
        technical = [scores[j.id] or 0 for j in jobs]
        base = Candidate(profile.id, "", "", (), "", 0, 0)
        cache = {}
        for values in product(*(choices[k] for k in FIELDS)):
            answers = dict(zip(FIELDS,values))
            target = eligible_top(replace(base,**answers), jobs, weights, technical, 3)
            for strategy in ("adaptive","fixed"):
                current = base
                asked = []
                while True:
                    key = (strategy,current)
                    if key not in cache:
                        cache[key] = question_plan(current,jobs,weights,3,technical=technical,
                                                   choices=choices,strategy=strategy)["field"]
                    field = cache[key]
                    if not field:
                        break
                    current = replace(current, **{field:answers[field]})
                    asked.append(field)
                order = eligible_top(current,jobs,weights,technical,3)
                rows.append(dict(profile=profile.id, answers=answers, strategy=strategy,
                                 asked=asked, exact=target==order))
    summary = {}
    for strategy in ("adaptive","fixed"):
        subset = [row for row in rows if row["strategy"]==strategy]
        summary[strategy] = dict(scenarios=len(subset), questions=mean(len(r["asked"]) for r in subset),
                                 exact=mean(r["exact"] for r in subset))
    return dict(summary=summary, choices=choices, cases=rows)


def load():
    with TestClient(app) as client:
        demo = client.get("/api/recruiter/demo").json()
        demo["method"] = "lexical"

        def request(_):
            started = perf_counter()
            response = client.post("/api/recruiter/rank", json=demo)
            response.raise_for_status()
            assert len(response.json()["candidates"]) == 3
            return (perf_counter()-started)*1000

        request(0)
        started = perf_counter()
        with ThreadPoolExecutor(max_workers=4) as workers:
            times = sorted(workers.map(request, range(100)))
        return dict(environment="In-process TestClient, synthetic 3-profile lexical ranking, one warmup",
                    workers=4, completed=len(times), p95_ms=times[94], mean_ms=mean(times),
                    seconds=perf_counter()-started)


if __name__ == "__main__":
    for name, fn in [("load-local",load), ("preference-stress",preferences)]:
        report = fn()
        print(name,report.get("summary",report))
        from report_paths import rerun
        destination = rerun((OUT/(name+".json")))
        destination.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
