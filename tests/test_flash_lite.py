"""Offline regression checks for model selection and the paired comparison."""
from io import BytesIO
import json
from urllib.error import HTTPError

import pytest

import evidenceguard as eg
from fixed_draft_gemini import compare


@pytest.mark.parametrize(("setting", "expected"), [
    (None, "gemini-3.5-flash-lite"), ("  ", "gemini-3.5-flash-lite"), ("custom", "custom")
])
def test_gemini_default_and_override(monkeypatch,setting,expected):
    monkeypatch.delenv("EVIDENCEGUARD_MODEL",raising=False)
    if setting is not None:
        monkeypatch.setenv("EVIDENCEGUARD_MODEL",setting)
    monkeypatch.setenv("GEMINI_API_KEY","test-fixture")
    seen = []

    def mock(request,timeout):
        seen.append(request.full_url)
        return BytesIO(json.dumps({"candidates":[{"content":{"parts":[{"text":"[]"}]}}]}).encode())

    monkeypatch.setattr(eg,"urlopen",mock)
    eg.gemini_json("test",{}, {})
    eg.gemini_json("test",{}, {},model="explicit")
    assert [url.split("/models/")[1] for url in seen] == [
        expected+":generateContent","explicit:generateContent"]
    response = eg.verify("Set up a broker.",eg.evidence_profile("Configured a broker."),"E1",
                         allow_model=True,provider=lambda *_: [])
    assert response["model_version"] == expected


def test_default_does_not_enable_calls(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    monkeypatch.setattr(eg,"urlopen",lambda *_a,**_k: pytest.fail("unexpected API access"))
    sources = eg.evidence_profile("Configured a broker.")
    assert eg.verify("Set up a broker.",sources,"E1")["mode"] == "rules"
    assert eg.verify("Set up a broker.",sources,"E1",allow_model=True)["verdict"] == "UNCERTAIN"


def test_failure_checkpoint_preserves_status_and_routes_once():
    rows = []
    calls = []

    def unavailable(*args,**kwargs):
        calls.append(1)
        raise HTTPError("test",429,"test",{},None)

    case = dict(id="D",source="Configured a broker.",draft="Set up a broker.",expected="SUPPORTED",
                category="paraphrase")
    report = compare([case],"test",provider=unavailable,checkpoint=rows.append)
    assert len(rows) == len(calls) == 1
    assert rows[0]["gemini"]["provider"]["http_status"] == 429
    assert rows[0]["guarded"]["actual"] == "UNCERTAIN"
    assert report["summary"]["gemini"]["successful_calls"] == 0


def test_published_comparison_matches_reference():
    from evaluate import ROOT, metrics, run

    report = json.loads((ROOT / "gemini-flash-lite.json").read_text())
    cases = report["cases"]
    assert [(c["id"], c["expected"]) for c in cases] == [
        (c["id"], c["expected"]) for c in run("heldout")["cases"]
    ]
    assert sum(c["tokens"] or 0 for c in cases) == report["summary"]["gemini"]["provider_tokens"]
    for arm, summary in report["summary"].items():
        rows = [dict(c, actual=c[arm] or "UNCERTAIN", latency_ms=c["ms"]) for c in cases]
        measured = metrics(rows)
        assert measured["counts"] == summary["counts"]
        assert measured["exact_verdict"] == summary["exact_verdict"]


@pytest.mark.parametrize(("error", "message"), [
    (HTTPError("test", 429, "private", {}, None), "quota"),
    (HTTPError("test", 503, "private", {}, None), "503"),
    (TimeoutError("private"), "timed out"),
    (ValueError("private"), "validation"),
])
def test_review_failure_explains_cause_without_leaking_data(error, message):
    def fail(*args):
        raise error

    evidence = eg.evidence_profile("Projects\nExplored prompt evaluation.")
    result = eg.verify("Designed an evaluation framework.", evidence, evidence[0].id, True, fail)
    assert result["verdict"] == "UNCERTAIN"
    assert message in result["reason"]
    assert "private" not in str(result)


def test_missing_key_gives_startup_guidance(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    evidence = eg.evidence_profile("Projects\nExplored prompt evaluation.")
    result = eg.verify("Designed an evaluation framework.", evidence, evidence[0].id, True)
    assert result["verdict"] == "UNCERTAIN"
    assert "start-gemini.ps1" in result["reason"]
