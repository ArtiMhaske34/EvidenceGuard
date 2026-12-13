import pytest

from core.benchmark_dataset import expanded, review_packet
from core.evaluation import evaluate, reviewed_judgments
from core.intelligence import evidence_graph
from core.matching import eligibility
from core.onboarding import onboarding
from core.run_benchmark import paired_interval


def test_expanded_is_reproducible_and_blind():
    candidates, jobs, labels = expanded()
    assert (len(candidates), len(jobs)) == (300, 60)
    assert len({c.id for c in candidates}) == 300
    assert expanded() == (candidates, jobs, labels)
    assert sum(map(len, labels.values())) == 18000
    assert sum(c.salary is None for c in candidates) == 30
    assert any("Dealbreaker" in eligibility(c, j)[0] for c in candidates for j in jobs)
    packet = review_packet(candidates,jobs)
    assert len(packet) == 960
    assert all(not row["technical_grade"] and not row["reviewer_id"] for row in packet)


def test_review_agreement_and_sparse_metrics():
    candidates, jobs, _ = expanded()
    job = jobs[0]
    blocked = next(c for c in candidates if eligibility(c,job)[0])
    eligible = next(c for c in candidates if not eligibility(c,job)[0])
    votes = [
        {"job_id":job.id,"candidate_id":c.id,"reviewer_id":reviewer,"technical_grade":grade}
        for c, grades in ((blocked,("3","3")), (eligible,("2","2")))
        for reviewer, grade in zip(("A", "B"), grades)
    ]
    assert reviewed_judgments(votes[:-1]) == {job.id:{blocked.id:3}}
    with pytest.raises(ValueError, match="Duplicate"):
        reviewed_judgments(votes + votes[:1])
    third = next(c for c in candidates if c.id not in {blocked.id,eligible.id})
    result = evaluate([blocked,eligible,third], [job], reviewed_judgments(votes), k=3)
    row = next(r for r in result["summary"] if r["pipeline"] == "keyword")
    assert row["precision"] == pytest.approx(2/3)
    assert row["eligible_precision"] == pytest.approx(1/3)
    assert row["judged@K"] == pytest.approx(2/3)
    assert any(r["grade"] is None for r in result["results"])


@pytest.mark.parametrize(("source", "expected"), [
    ("print('FastAPI production system')", "Self-reported"),
    ("from fastapi import FastAPI as Framework", "Partially supported"),
    ("import requests as FastAPI\nFastAPI.get('https://invalid.local')", "Self-reported"),
    ("from fastapi import FastAPI\nFastAPI = dict\napp = FastAPI()", "Partially supported"),
    ("from fastapi import FastAPI\nif False:\n    app = FastAPI()", "Partially supported"),
    ("from fastapi import FastAPI\napp = FastAPI()\n@app.get('/')\ndef view():\n    raise NotImplementedError", "Partially supported"),
    ("from fastapi import FastAPI as App\napp = App()\n@app.get('/')\ndef view():\n    return {'ok': True}", "Supported"),
])
def test_adversarial_fastapi_claim(source, expected):
    assert evidence_graph(["FastAPI"], {"claim.py":source}, ["fastapi"])[0]["status"] == expected


def test_onboarding_policy_is_paired_and_budgeted():
    candidates, jobs, _ = expanded()
    results = onboarding(candidates[30:40],jobs[:10],(.55,.2,.2,.05),3)
    rows = results["results"]
    assert rows
    assert all(row["questions"] <= 3 and 0 <= row["top_k_overlap"] <= 1 for row in rows)
    assert {row["candidate"] for row in rows if row["strategy"] == "adaptive"} == {
        row["candidate"] for row in rows if row["strategy"] == "fixed"
    }
    assert paired_interval(rows, "questions") is not None
