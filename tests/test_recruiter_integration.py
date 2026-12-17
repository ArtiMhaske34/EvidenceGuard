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
