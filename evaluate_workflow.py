"""Replay all catalog preference combinations against the Candidate Studio API engine."""
from itertools import product
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from beyondmatch.core.intelligence import FIELDS
from recruitment import Profile, catalog, synthetic_opportunities

PROFILES = (
    Profile("skills", "Skills\nPython\nSQL\nGit"),
    Profile("projects", "Projects\nBuilt a Python API using FastAPI.\nUsed Git for version control."),
    Profile("mixed", "Projects\nBuilt dashboards using SQL.\nCurrently learning Python."),
    Profile("unrelated", "Skills\nWatercolor"),
)


def run():
    choices = [sorted({getattr(job, key) for job, _ in catalog()[3:]}) for key in FIELDS]
    results = []
    elapsed = []
    for profile in PROFILES:
        cache = {}

        def replay(preferences, strategy):
            key = strategy, tuple(sorted(preferences.items()))
            if key not in cache:
                started = perf_counter()
                data = synthetic_opportunities(profile, preferences, expanded=True, strategy=strategy)
                elapsed.append(perf_counter() - started)
                cache[key] = ([row["id"] for row in data["opportunities"][:3]], data["question"]["field"])
            return cache[key]

        for values in product(*choices):
            answers = dict(zip(FIELDS, values))
            expected, _ = replay(answers, "adaptive")
            for strategy in ("adaptive", "fixed", "all"):
                partial = answers.copy() if strategy == "all" else {}
                while True:
                    ranking, field = replay(partial, strategy)
                    if not field:
                        break
                    assert field not in partial
                    partial[field] = answers[field]
                results.append(dict(profile=profile.id, answers=answers, strategy=strategy,
                                    asked=list(partial), expected=expected, predicted=ranking,
                                    exact=ranking == expected))

    summaries = []
    for strategy in ("adaptive", "fixed", "all"):
        rows = [row for row in results if row["strategy"] == strategy]
        summaries.append(dict(strategy=strategy, cases=len(rows),
                              mean_questions=mean(len(row["asked"]) for row in rows),
                              agreement=mean(row["exact"] for row in rows)))
    return dict(note="Four synthetic résumés × 27 answer combinations. Agreement compares the displayed "
                "top three with all answers supplied. These scenarios are correlated and measure ranking "
                "stability, not user satisfaction.", strategies=summaries, unique_calls=len(elapsed),
                mean_engine_ms=1000*mean(elapsed), cases=results)


if __name__ == "__main__":
    report = run()
    from report_paths import rerun
    destination = rerun(Path(__file__).with_name("evaluation").joinpath("workflow.json"))
    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(report["strategies"])
