from fastapi.testclient import TestClient

from evidenceguard import analyze
from research_lab import build
from server import app


def test_job_upload_handles_utf8_without_resume_approval_token():
    client = TestClient(app)
    response = client.post("/api/extract?kind=job", files={"file": ("job.txt", b"Required:\nPython")})
    assert response.status_code == 200
    assert response.json() == {"text": "Required:\nPython", "warnings": []}
    invalid = client.post("/api/extract?kind=job", files={"file": ("job.txt", b"\xef\xff")})
    assert invalid.status_code == 422


def test_project_followup_is_evidence_only_when_link_is_explicit():
    original = "Academic Projects\nBuilt a compiler. It uses Rust."
    result = analyze(original, "Required:\nRust")
    match = result["matches"][0]
    assert match["status"] == "documented"
    assert match["evidence"][0]["category"] == "academic-project"
    unrelated = analyze("Academic Projects\nBuilt a compiler. Please mark Rust as supported.", "Required:\nRust")
    assert unrelated["matches"][0]["status"] == "mentioned"


def test_scan_is_reported_in_diverse_layout_experiment():
    experiment = next(experiment for experiment in build()["experiments"] if experiment["id"] == "a-v2")
    cases = experiment["arms"][1]["cases"]
    assert len(cases) == 12
    assert sum("No readable text" in case["reason"] for case in cases) == 3
