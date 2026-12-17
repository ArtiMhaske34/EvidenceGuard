from io import BytesIO

from docx import Document
from fastapi.testclient import TestClient

from server import app

client = TestClient(app)


def test_demo_distinguishes_project_learning_and_mention(monkeypatch):
    monkeypatch.delenv("BEYONDMATCH_MODEL", raising=False)
    demo = client.get("/api/recruiter/demo").json()
    report = client.post("/api/recruiter/rank", json=demo).json()
    rows = report["candidates"]
    assert rows[0]["id"] == "B"
    cases = {row["id"]:row for row in rows}
    assert cases["A"]["requirements"][0]["status"] == "mentioned"
    assert cases["C"]["requirements"][0]["status"] == "learning or unsure"
    assert cases["C"]["review_required"] == ["R1"]
    assert cases["B"]["requirements"][0]["evidence"][0]["category"] == "project"


def test_upload_provenance_and_unsupported_rewrite():
    document = Document()
    document.add_paragraph("Projects")
    document.add_paragraph("Built a web tool using Python.")
    raw = BytesIO()
    document.save(raw)
    result = client.post("/api/extract",files={"file":("example.docx",raw.getvalue())})
    assert result.status_code == 200
    extracted = result.json()
    candidate = {"id":"Test", "resume":extracted["text"], "extraction_token":extracted["token"]}
    query = {"job":"Required:\nPython\nAWS", "candidates":[candidate]}
    report = client.post("/api/recruiter/rank", json=query).json()["candidates"][0]
    sources = report["requirements"][0]["evidence"]
    assert sources[0]["reference"] == extracted["references"][sources[0]["id"][1:]]
    assert report["review_required"] == ["R2"]
    rewrite = client.post("/api/verify",json={"resume":candidate["resume"],"job":query["job"],
        "draft":"Built a web tool using Python with AWS.", "source_id":sources[0]["id"]}).json()
    assert rewrite["verdict"] == "INSUFFICIENT EVIDENCE"
    assert "approval_token" not in rewrite


def test_validation_and_missing_evidence_does_not_filter():
    person = {"id":"A","resume":"Skills\nPython"}
    assert client.post("/api/recruiter/rank",json={"job":"AWS","candidates":[person,person]}).status_code == 422
    response=client.post("/api/recruiter/rank",json={"job":"Required:\nAWS","candidates":[person]})
    assert response.json()["candidates"][0]["review_required"] == ["R1"]
    assert client.get("/recruiter").status_code == 200


def test_candidate_opportunities_reuse_candidate_clarification():
    body = {"resume":"Skills\nPython", "confirmed":[{"category":"project",
            "example":"Built a lab dashboard using AWS."}]}
    data = client.post("/api/opportunities", json=body).json()
    assert data["synthetic"]
    cloud = next(row for row in data["opportunities"] if row["title"] == "Cloud tools internship")
    source = cloud["requirements"][0]["evidence"][0]
    assert source["id"] == "C1" and source["provenance"] == "candidate"


def test_equivalence_keeps_unknown_and_does_not_change_ranking():
    demo = client.get("/api/recruiter/demo").json()
    rows = client.post("/api/recruiter/rank", json=demo).json()["candidates"]
    scenarios = {row["id"]: row["qualification"] for row in rows}
    assert scenarios["B"] == {"original": "review", "with_alternative": "match"}
    assert scenarios["C"] == {"original": "unknown", "with_alternative": "unknown"}
    for candidate in demo["candidates"]:
        candidate.pop("artifact", None)
    demo["alternative"] = ""
    baseline = client.post("/api/recruiter/rank", json=demo).json()["candidates"]
    for key in ("id", "score", "review_required"):
        assert [row[key] for row in rows] == [row[key] for row in baseline]


def test_code_signals_are_traceable_and_cannot_clear_review():
    demo = client.get("/api/recruiter/demo").json()
    demo["job"] = "Required:\nFastAPI"
    demo["candidates"][0]["resume"] = "Skills\nFastAPI"
    demo["candidates"][2]["artifact"] = demo["candidates"][1]["artifact"].replace(
        'return {"ok": True}', "raise NotImplementedError")
    rows = client.post("/api/recruiter/rank", json=demo).json()["candidates"]
    graph = {row["id"]: row["graph"][0] for row in rows}
    assert graph["A"]["sources"] and graph["A"]["status"] == "Partially supported"
    assert graph["B"]["status"] == "Supported"
    assert any(hit["line"] == 4 for hit in graph["B"]["matches"])
    assert graph["C"]["status"] != "Supported"
    assert all(row["review_required"] == ["R1"] for row in rows)


def test_opportunities_adapt_to_skips_and_preserve_scores():
    body = {"resume": "Skills\nPython", "expanded": True}
    first = client.post("/api/opportunities", json=body).json()
    assert len(first["opportunities"]) == 60
    field = first["question"]["field"]
    assert field and first["question"]["options"]
    second = client.post("/api/opportunities", json={**body, "skipped": [field]}).json()
    assert second["question"]["field"] != field
    body.update(mode="Remote", location="Pune", stage="Startup")
    final = client.post("/api/opportunities", json=body).json()
    assert final["question"]["field"] is None
    before = {row["id"]: row["evidence"] for row in first["opportunities"]}
    assert before == {row["id"]: row["evidence"] for row in final["opportunities"]}
    assert any(row["preference"] == 1 for row in final["opportunities"])
    assert all(abs(row["score"] - .75 * row["evidence"] - .25 * row["preference"]) < 1e-9
               for row in final["opportunities"])
    assert client.post("/api/opportunities", json={**body, "mode": "invalid"}).status_code == 422


def test_overview_and_research_reports():
    assert client.get("/overview").status_code == 200
    for name in ("workflow", "catalog", "onnx"):
        assert client.get("/api/lab/recruitment/" + name).json()
    assert client.get("/api/lab/recruitment/private").status_code == 422
