from dataclasses import replace
import json
from pathlib import Path

import pytest

from core.dataset import demo, export_records, import_records
from core.evaluation import LABELS, evaluate, metrics
from core.matching import Candidate, eligibility, rank, scenarios


def test_empty_and_deterministic():
    candidates, jobs = demo()
    job = replace(jobs[0], description="")
    assert rank(job, []) == []
    assert rank(job, candidates) == rank(job, list(reversed(candidates)))


def test_unknown_year_and_compensation():
    candidates, jobs = demo()
    job = replace(jobs[0], graduation=2020)
    assert eligibility(candidates[3], job) == ([], ["Compensation", "Graduation year"])
    assert {"Graduation year", "Compensation"} <= set(eligibility(candidates[2], job)[0])


def test_counterfactual_requires_both_approvals():
    candidates, jobs = demo()
    result = scenarios(jobs[0], candidates, {"equivalents": ("Electronics",), "projects": True})
    assert all("C02" not in row["added"] for row in result[:-1])
    assert result[-1]["added"]["C02"] == ["Degree", "Experience"]
    assert "C05" not in {row["id"] for row in result[-1]["rows"]}
    assert len(scenarios(replace(jobs[0], flexible=()), candidates, {"projects": True})) == 1


def test_dataset_validation():
    candidates, _ = demo()
    assert import_records(export_records(candidates).encode(), "json", Candidate) == candidates
    with pytest.raises(ValueError, match="unique"):
        import_records(export_records([candidates[0]]*2).encode(), "json", Candidate)
    with pytest.raises(ValueError):
        import_records(b'[{"id":null}]', "json", Candidate)


def test_metrics_and_experiment():
    assert metrics(["B", "C"], {"A": 3, "B": 1}, 2)["recall"] == .5
    assert metrics(["B", "C"], {"A": 3, "B": 1}, 2)["precision"] == .5
    assert metrics(["A", "B"], {"A": 3, "B": 1}, 2)["ndcg"] == 1
    candidates, jobs = demo()
    result = evaluate(candidates, jobs, json.loads(LABELS.read_text()), 5)
    assert next(r for r in result["summary"] if r["pipeline"]=="proposed")["eligibility violations"] == 0
    assert result["results"]
