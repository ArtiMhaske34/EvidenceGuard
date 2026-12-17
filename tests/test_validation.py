from urllib.error import HTTPError
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import evidenceguard as eg
from documents import extract
from evaluate_scale import ndcg
from evaluate_reliability import evaluate
from research_lab import document_case
from review_rankings import compare
from server import app, feedback_db

client = TestClient(app)


def test_ties_are_averaged_across_cutoff():
    assert ndcg([0,1],[0,3],[.5,.5],1) == .5
    assert ndcg([1,0],[0,3],[.5,.5],1) == .5
    assert ndcg([0,1],[0,0],[.5,.4]) is None


def test_blind_review_rejects_missing_or_duplicate_reviewers():
    packet = {("j","c"): dict(title="Role",description="Job",criteria="SQL",resume="Skills")}
    def reviewer(name):
        return {k:dict(v,reviewer=name,technical_grade_0_to_3="1",reason="Mention") for k,v in packet.items()}
    with pytest.raises(ValueError):
        compare(packet,reviewer("A"),reviewer("A"))
    assert compare(packet,reviewer("A"),reviewer("B"))["agreement"] == 1


def test_regression_and_challenge_stay_separate():
    result = evaluate()
    assert result["regression"]["metrics"]["counts"]["tp"] == 22
    for key in ("development","regression","challenge"):
        assert result[key]["metrics"]["unsafe_acceptance"]["numerator"] == 0


def test_scan_overrides_require_confirmation(monkeypatch):
    import scan_reader
    monkeypatch.setattr(scan_reader, "read_page", lambda data,number: [
        ("Projects",dict(page=number,ocr_line=1),True),
        ("Built a service using Go.",dict(page=number,ocr_line=2),True)])
    name, data = document_case(dict(format="pdf", id="mock", scan=True, reference="Synthetic"))
    result = extract(name,data,ocr=True)
    profile = eg.evidence_profile(result["text"],references=result["references"])
    assert eg.verify(profile[0].quote,profile,"E2")["verdict"] == "UNCERTAIN"
    assert eg.match_requirement(eg.requirements("Go")[0],profile)["status"] == "needs confirmation"
    assert result["warnings"]


@pytest.mark.parametrize(("code","attempts"), [(429,1),(403,1),(503,3),(502,3)])
def test_provider_retry_cap(monkeypatch,code,attempts):
    monkeypatch.setenv("GEMINI_API_KEY","test-fixture")
    monkeypatch.setenv("EVIDENCEGUARD_RETRIES","2")
    monkeypatch.setattr(eg.time,"sleep",lambda _:None)
    send = MagicMock(side_effect=HTTPError("test",code,"test",{},None))
    monkeypatch.setattr(eg,"urlopen",send)
    with pytest.raises(HTTPError):
        eg.gemini_json("test",{}, {},model="fixture")
    assert send.call_count == attempts


def test_roles_and_monitoring(monkeypatch):
    monkeypatch.setenv("EVIDENCEGUARD_ADMIN_PASSWORD","local-test")
    monkeypatch.setenv("EVIDENCEGUARD_CANDIDATE_PASSWORD","test")
    monkeypatch.setenv("EVIDENCEGUARD_RECRUITER_PASSWORD","other")
    assert client.get("/api/recruiter/demo").status_code == 401
    assert client.get("/api/recruiter/demo",auth=("candidate","test")).status_code == 403
    assert client.get("/api/recruiter/demo",auth=("recruiter","other")).status_code == 200
    assert client.get("/api/developer/metrics",auth=("recruiter","other")).status_code == 403
    result = client.get("/api/developer/metrics",auth=("admin","local-test"))
    assert result.status_code == 200 and "requests" in result.json()


def test_opt_in_retention(monkeypatch,tmp_path):
    monkeypatch.setenv("EVIDENCEGUARD_DB",str(tmp_path/"test.db"))
    db = feedback_db()
    db.execute("INSERT INTO feedback(timestamp) VALUES ('2000-01-01')")
    db.commit()
    db.close()
    monkeypatch.setenv("EVIDENCEGUARD_RETENTION_DAYS","30")
    db = feedback_db()
    assert db.execute("SELECT COUNT(*) FROM feedback").fetchone()[0] == 0
    db.close()


def test_multifile_and_clarification():
    candidate = {"id":"X","resume":"Skills\nFastAPI","samples":["import fastapi","import os"]}
    body = dict(job="Required:\nFastAPI",candidates=[candidate])
    row = client.post("/api/recruiter/rank",json=body).json()["candidates"][0]
    assert row["graph"][0]["matches"][0]["source"] == "attachment-1.py"
    assert row["review_required"] == ["R1"]
    candidate["confirmed"] = [dict(category="project",example="Built a FastAPI service.")]
    updated = client.post("/api/recruiter/rank",json=body).json()["candidates"][0]
    assert updated["review_required"] == []
    assert any(s["provenance"]=="candidate" for s in updated["requirements"][0]["evidence"])
    candidate["samples"] = ["x"]*4
    assert client.post("/api/recruiter/rank",json=body).status_code == 422


def test_published_comparisons():
    for name in ("scale","scale-augmented"):
        data = client.get("/api/lab/validation/"+name).json()
        assert len(data["development"]) == 28
        assert len(data["heldout"]["default"]["rows"]) == 20
        assert len(data["pooled"]["default"]["rows"]) == 60
        assert data["development"][data["selected"]] == max(data["development"].values())
    assert client.get("/api/lab/validation/private").status_code == 422


def test_continuation_requires_same_source_and_preserves_citations():
    req = eg.requirements("SQL")[0]
    text = "Projects\nBuilt reports using\nSQL."
    match = eg.match_requirement(req,eg.evidence_profile(text))
    assert match["status"] == "documented"
    assert [s["id"] for s in match["evidence"]] == ["E2","E3"]
    refs = {"2":{"page":1},"3":{"page":2}}
    assert eg.match_requirement(req,eg.evidence_profile(text,references=refs))["status"] == "mentioned"
    negative = "Projects\nBuilt reports without using\nSQL."
    assert eg.match_requirement(req,eg.evidence_profile(negative))["status"] != "documented"
