import io

import pytest
from docx import Document
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from documents import extract
from evaluate import metrics
from evidenceguard import analyze, evidence_profile, verify
from server import app


RESUME = "Projects\nBuilt a retrieval-augmented generation assistant with Python.\nEducation\nGraduated in 2026."
JOB = "Required:\nPython\nPlaywright\nGraduated in 2025\n4 years of professional Python experience\nPreferred:\nRAG"
DRAFT = "Developed a RAG assistant with Python."


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCEGUARD_DB", str(tmp_path / "feedback.sqlite3"))
    return TestClient(app)


def test_matching_preserves_context_and_invites_clarification():
    matches = analyze(RESUME, JOB)["matches"]
    status = {item["text"]: item for item in matches}
    assert status["Python"]["evidence"][0]["category"] == "project"
    assert status["Playwright"]["status"] == "missing evidence"
    assert "playwright" in status["Playwright"]["question"]
    assert status["RAG"]["status"] == "documented"
    assert status["Graduated in 2025"]["status"] == "potential eligibility conflict"
    assert status["4 years of professional Python experience"]["status"] == "needs confirmation"


def test_minimum_professional_experience_requires_explicit_employment_claim():
    job = "Required:\nAt least 4 years of professional Python experience"
    project = "Projects\n5 years of professional Python experience."
    work = "Employment\n5 years of professional Python experience."
    assert analyze(project, job)["eligibility"][0]["status"] == "needs confirmation"
    assert analyze(work, job)["eligibility"][0]["status"] == "documented"
    for claimed in ["1.5 years", "Up to 5 years"]:
        text = f"Employment\n{claimed} of professional Python experience."
        assert analyze(text, job)["eligibility"][0]["status"] == "needs confirmation"


def test_project_title_alone_is_a_mention():
    result = analyze("Projects\nPython assistant", "Required:\nPython")
    assert result["matches"][0]["status"] == "mentioned"


@pytest.mark.parametrize(("category", "expected"), [("project", "documented"), ("learning", "learning or unsure"),
                                                    ("none", "skill gap"), ("unsure", "learning or unsure")])
def test_confirmed_information_retains_provenance(category, expected):
    result = analyze(RESUME, "Playwright", [{"category": category, "example": "Playwright — coursework detail"}])
    assert result["matches"][0]["status"] == expected
    assert result["matches"][0]["evidence"][0]["provenance"] == "candidate"


@pytest.mark.parametrize(("source", "draft", "expected"), [
    ("Built a RAG assistant.", "Developed a retrieval-augmented generation assistant.", "SUPPORTED"),
    ("Used Python.", "Used Python and Zig.", "UNCERTAIN"),
    ("Prepared release notes.", "Prepared release notes using Vale.", "INSUFFICIENT EVIDENCE"),
    ("Built a dashboard.", "Built a dashboard for 200 clients.", "INSUFFICIENT EVIDENCE"),
    ("Did not release the package.", "Released the package.", "CONTRADICTED"),
    ("Worked without VM access.", "Worked with VM access.", "CONTRADICTED"),
    ("Investigated a stale cache.", "Fixed a stale cache.", "INSUFFICIENT EVIDENCE"),
    ("Built a report using SQL.", "Created a report using SQL.", "SUPPORTED"),
    ("Did not use Go.", "Used Go.", "CONTRADICTED"),
    ("Cut p50 latency to 5 ms and p95 to 8 ms.", "Cut p50 latency to 8 ms and p95 to 5 ms.", "CONTRADICTED"),
    ("Reduced latency to 8 ms.", "Reduced latency to 8 seconds.", "CONTRADICTED"),
    ("Built a local demo.", "Deployed a production system.", "INSUFFICIENT EVIDENCE"),
])
def test_local_verification(source, draft, expected):
    assert verify(draft, evidence_profile("Projects\n" + source), "E2")["verdict"] == expected


@pytest.mark.parametrize("case", ["bad id", "bad quote", "invalid response", "timeout", "unsupported coverage", "model agrees"])
def test_semantic_provider_fails_closed(case):
    draft = "Implemented an assistant."
    evidence = evidence_profile("Projects\nBuilt an assistant.")

    def provider(_draft, _sources):
        if case == "timeout":
            raise TimeoutError
        if case == "invalid response":
            return {"claims": []}
        return [dict(text="assistant" if case == "unsupported coverage" else draft,
                     evidence_id="E35" if case == "bad id" else "E2",
                     quote="Used Python." if case == "bad quote" else "Built an assistant.",
                     verdict="SUPPORTED", reason="Fixture", risk="meaning", correction="")]

    result = verify(draft, evidence, "E2", allow_model=True, provider=provider)
    assert result["verdict"] == "UNCERTAIN"
    assert result["state"] == "Clarification needed"


def test_approval_snapshot_includes_inputs_and_draft(client):
    review = dict(resume=RESUME, job=JOB, draft=DRAFT, source_id="E2")
    checked = client.post("/api/verify", json=review)
    assert checked.status_code == 200, checked.text
    token = checked.json()["approval_token"]
    initial = client.post("/api/approve", json=dict(review=review, token=token))
    assert initial.json()["text"] == DRAFT
    for edit in (dict(job=JOB + "\nSQL"), dict(draft=DRAFT + " Deployed to AWS."),
                 dict(resume=RESUME + "\nC++")):
        changed = client.post("/api/approve", json=dict(review={**review, **edit}, token=token))
        assert changed.status_code == 409


def test_feedback_persists_and_can_be_confirmed_and_deleted(client, tmp_path):
    session = "b58d5060-fca0-4ccc-844a-428942fa2a5a"
    entry = dict(session=session, suggestion="E2", useful=False, reason="unclear",
                 comment="Synthetic test note", verdict="UNCERTAIN", correction_status="rejected", mode="rules")
    assert client.post("/api/feedback", json=dict(entry, consent=False)).status_code == 422
    assert client.post("/api/feedback", json=dict(entry, consent=True)).status_code == 201
    assert (tmp_path / "feedback.sqlite3").exists()
    new_client = TestClient(app)
    view = new_client.get("/api/developer/feedback").json()
    assert view["groups"] == [{"reason": "unclear", "count": 1}]
    report = view["reports"][0]
    assert new_client.post(f"/api/developer/feedback/{report['id']}/confirm").json()["confirmed"]
    assert new_client.get("/api/developer/feedback").json()["reports"][0]["confirmed"]
    assert client.post("/api/feedback", json=dict(entry, consent=True)).status_code == 201
    newest = new_client.get("/api/developer/feedback").json()["reports"][0]
    assert new_client.post(f"/api/developer/feedback/{newest['id']}/dismiss").json()["dismissed"]
    assert new_client.get("/api/developer/feedback").json()["reports"][0]["confirmed"] == -1
    assert new_client.delete(f"/api/feedback/{session}").json() == {"deleted": 2}


def make_pdf(columns=False, blank=False):
    stream = io.BytesIO()
    document = canvas.Canvas(stream, pagesize=(595, 842))
    if columns:
        rows = [(55, 742, "Projects"), (55, 722, "Built a Python assistant."),
                (325, 742, "Education"), (325, 722, "Graduated in 2026.")]
    else:
        rows = [(55, 742 - 20 * i, line) for i, line in enumerate(
            ("Projects", "Built a Python assistant.", "Education", "Graduated in 2026."))]
    if not blank:
        for x, y, line in rows:
            document.drawString(x, y, line)
    document.showPage()
    document.save()
    return stream.getvalue()


def make_docx():
    document = Document()
    document.add_heading("Projects", 1)
    document.add_paragraph("Built a Python assistant.")
    table = document.add_table(rows=2, cols=1)
    table.cell(0, 0).text = "Education"
    table.cell(1, 0).text = "Graduated in 2026."
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


@pytest.mark.parametrize(("filename", "builder", "reference"), [
    ("resume.pdf", make_pdf, "page"), ("resume.pdf", lambda: make_pdf(True), "page"),
    ("resume.docx", make_docx, "paragraph"),
])
def test_layout_stability_and_signed_provenance(client, filename, builder, reference):
    response = client.post("/api/extract", files={"file": (filename, builder())})
    assert response.status_code == 200, response.text
    document = response.json()
    inputs = dict(resume=document["text"], job="Python", extraction_token=document["token"])
    evidence = client.post("/api/analyze", json=inputs).json()["evidence"]
    assert [(item["quote"], item["category"]) for item in evidence] == [
        ("Built a Python assistant.", "project"), ("Graduated in 2026.", "education")]
    assert reference in evidence[0]["reference"]
    inputs["resume"] += "\nAdditional text"
    changed = client.post("/api/analyze", json=inputs).json()["evidence"]
    assert changed[0]["reference"] == {"line": 2}


def test_invalid_and_scanned_document(client):
    assert client.post("/api/extract", files={"file": ("resume.pdf", b"BAD")}).status_code == 422
    with pytest.raises(ValueError, match="No readable text"):
        extract("resume.pdf", make_pdf(blank=True))


def test_cross_origin_request_is_rejected(client):
    assert client.get("/", headers={"Origin": "https://elsewhere.invalid"}).status_code == 403


def test_metric_denominators_keep_abstentions_visible():
    rows = [{"expected": expected, "actual": actual, "latency_ms": latency}
            for expected, actual, latency in [
                ("CONTRADICTED", "CONTRADICTED", 1), ("INSUFFICIENT EVIDENCE", "UNCERTAIN", 2),
                ("CONTRADICTED", "SUPPORTED", 3), ("SUPPORTED", "UNCERTAIN", 4),
                ("SUPPORTED", "INSUFFICIENT EVIDENCE", 5), ("SUPPORTED", "SUPPORTED", 6)]]
    result = metrics(rows)
    assert result["precision"]["value"] == .5
    assert result["recall"]["value"] == 1 / 3
    assert result["f1"]["value"] == .4
    assert result["unsafe_acceptance"]["value"] == 1 / 3
    assert result["false_block"]["value"] == 2 / 3
    assert result["abstention"]["value"] == 2 / 6
    assert result["median_ms"] == 3.5
    assert result["p95_ms"] == 6
    assert metrics([])["precision"]["value"] is None
