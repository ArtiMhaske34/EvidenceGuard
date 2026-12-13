import pytest

from blind_review import PACKET, read_csv, review
from fixed_draft_gemini import compare


def test_blind_intake_requires_distinct_agreement():
    packet = read_csv(PACKET)
    assert len(packet) == 24
    assert review(packet, packet)["metrics"] is None
    a = dict(packet[0], reviewer_id="A", verdict="SUPPORTED", reason="Same action.")
    b = dict(a, reviewer_id="B")
    assert review(packet,[a,b])["accepted_consensus"] == 1
    assert review(packet,[a,dict(b,verdict="CONTRADICTED")])["disputed"] == [a["id"]]
    with pytest.raises(ValueError):
        review(packet,[a,a])
    with pytest.raises(ValueError):
        review(packet,[dict(a,source="altered")])


def test_fixed_draft_runner_records_model_and_guarded_results():
    def provider(draft, sources, *, model):
        assert model == "test-fixture"
        return ([{"text":draft,"evidence_id":sources[0]["id"],"quote":sources[0]["quote"],
                  "verdict":"SUPPORTED","reason":"Test response.","risk":"","correction":""}],
                {"totalTokenCount":24}, "fixture-revision")

    case = dict(id="T1",source="Built a timer.",draft="Built a timer with htmx.",
                expected="INSUFFICIENT EVIDENCE",category="new tool")
    report = compare([case],"test-fixture",provider)
    assert report["summary"]["gemini"]["unsafe_acceptance"]["numerator"] == 1
    assert report["summary"]["guarded"]["unsafe_acceptance"]["numerator"] == 0
    assert report["summary"]["guarded"]["network_calls"] == 0
    assert report["summary"]["gemini"]["provider_tokens"] == 24


def test_fixed_draft_runner_keeps_provider_failures_visible():
    def provider(*args, **kwargs):
        raise OSError("test provider offline")

    case = dict(id="T2",source="Built a timer.",draft="Designed a timing mechanism.",
                expected="SUPPORTED",category="paraphrase")
    result = compare([case],"test-fixture",provider)
    assert result["arms"]["gemini"][0]["provider"]["status"] == "failed"
    assert result["summary"]["gemini"]["successful_calls"] == 0
    assert result["arms"]["guarded"][0]["actual"] == "UNCERTAIN"
