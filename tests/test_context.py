import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
import recruitment
import server
from documents import extract
from evaluate_challenges import stress
from pilot_recheck import recheck
from review_rankings import evaluate_consensus

client = TestClient(server.app)


def test_constraints_move_only_explicit_conflicts_and_preserve_scores():
    body = dict(job="Required:\nSQL",role=dict(years=2,budget=20,mode="Remote"),
                candidates=[dict(id="A",resume="Projects\nBuilt reports using SQL.",
                                 conditions=dict(years=1,budget=21,exclusions="remote")),
                            dict(id="B",resume="Skills\nSQL")])
    baseline = client.post("/api/recruiter/rank",json=body).json()["candidates"]
    adjusted = client.post("/api/recruiter/rank",json=dict(body,prioritize=True)).json()["candidates"]
    assert [r["id"] for r in baseline] == ["A","B"]
    assert adjusted == baseline[::-1]
    assert adjusted[1]["conditions"]["conflicts"] == ["Experience","Compensation","Work mode"]
    assert len(adjusted[0]["conditions"]["unknown"]) == 3
    body["role"]["years"] = -2
    assert client.post("/api/recruiter/rank",json=body).status_code == 422


def test_context_and_no_model_fallback(monkeypatch):
    cases = [recruitment.Profile("A","Projects\nI attended training and have no project experience.\nSkills\nGo"),
             recruitment.Profile("B","Projects\nUsed Go for background tasks.\nContact\nexample@example.org")]
    def fake(query, docs, **kwargs):
        assert "example@" not in str(docs)
        return [.1,.1], [.9,.8] if kwargs.get("semantic", True) else None
    monkeypatch.setattr(recruitment,"relevance",fake)
    result = recruitment.rank_profiles("Go",cases,"semantic",context="Build a scheduler")
    assert result["context_used"]
    assert result["candidates"][0]["id"] == "B"
    assert result["candidates"][1]["semantic"] == pytest.approx(.225)
    monkeypatch.setattr(recruitment,"relevance",lambda *args,**kwargs: ([.2,.1],None))
    fallback = recruitment.rank_profiles("Go",cases,"semantic",context="Build a scheduler")
    assert not fallback["context_used"] and fallback["method"]=="TF-IDF fallback"


def test_busy_returns_retry_and_does_not_leak_semaphore():
    for _ in range(4):
        assert server.HEAVY_REQUESTS.acquire(blocking=False)
    try:
        assert client.post("/api/recruiter/rank",json={}).status_code == 429
    finally:
        for _ in range(4):
            server.HEAVY_REQUESTS.release()
    assert client.post("/api/recruiter/rank",json={}).status_code == 422


def test_unreviewed_packets_do_not_get_metrics():
    packet = {("job","candidate"):dict(resume="SQL",criteria="SQL",title="Data",description="Queries")}
    def copy(name,grade):
        return {key:dict(value,reviewer=name,technical_grade_0_to_3=grade,reason="test") for key,value in packet.items()}
    result = evaluate_consensus(packet,copy("A","2"),copy("B","1"))
    assert result["mean_ndcg_at_5"] is None and result["scored_jobs"] == 0


def test_optional_provider_stops_after_two_failures():
    provider = Mock(side_effect=TimeoutError())
    result = recheck("mock",provider,lambda _:None)
    assert provider.call_count == 2 and len(result["unattempted"])==5


def test_image_disabled_by_default_and_ocr_citations(monkeypatch):
    import scan_reader
    monkeypatch.setattr(scan_reader,"read_image",lambda _: [("SQL",{"page":1,"ocr_line":1},True)])
    with pytest.raises(ValueError,match="OCR"):
        extract("resume.jpg",b"sample",ocr=False)
    assert extract("resume.png",b"sample",ocr=True)["references"]["1"]["ocr_line"]==1


def test_frozen_stress_cases():
    root = Path(__file__).parents[1]/"evaluation"
    baseline = json.loads((root/"verifier-stress-3.json").read_text())
    report = stress()
    assert report["input_sha256"] == baseline["stress"]["input_sha256"]
    assert report["metrics"]["counts"]["unsafe"] == 0
    assert report["metrics"]["counts"]["tp"] == 48


@pytest.mark.parametrize("skill",["AWS","SQL","Rust","Go","Python","Docker","Kafka","Grafana"])
def test_passive_clarification_and_contact_invariance(skill):
    passive = f"Projects\nA dashboard was built using {skill}."
    role = "Required:\n"+skill
    before = recruitment.rank_profiles(role,[recruitment.Profile("A",passive)])["candidates"][0]
    assert "own contribution" in before["requirements"][0]["question"]
    assert before["review_required"]
    answer = (dict(category="project",example=f"I built the dashboard using {skill}."),)
    profiles = [recruitment.Profile(key,"Contact\n"+name+"\n"+passive,answer)
                for key,name in [("A","Example A"),("B","Example B")]]
    rows = recruitment.rank_profiles(role,profiles)["candidates"]
    assert rows[0]["score"] == rows[1]["score"]
    assert all(row["evidence"] == 1 and not row["review_required"] for row in rows)
    assert rows[0]["requirements"][0]["evidence"][-1]["provenance"] == "candidate"
