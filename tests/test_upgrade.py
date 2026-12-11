import pytest

from evaluate import wilson95
from form_benchmark import plan
from quality_gate import compare, snapshot
from routing_eval import route_case, usage_summary


def test_profile_without_work_tenure_stays_blank_in_form():
    field = {"id": "f12", "text": "How many years have you worked professionally with Python?"}
    assert plan(field, {"project_count": 3}, True).kind == "tenure"
    assert plan(field, {"project_count": 3}, True).value is None
    assert plan({"id": "f22", "text": "National identification number"}, {}, True).value is None


def test_model_route_skips_provider_on_decisive_local_result():
    def unavailable(*args, **kwargs):
        pytest.fail("Decisive local case called provider")
    case = dict(source="Built a Python parser.", draft="Developed a Python parser.")
    result = route_case(case, "adaptive", "light", "strong", unavailable)
    assert result["actual"] == "SUPPORTED"
    assert result["calls"] == []


def test_provider_failure_escalates_once_then_abstains():
    def unavailable(*args, **kwargs):
        raise TimeoutError
    case = dict(source="Built a parser.", draft="Wrote a parser using Kotlin.")
    result = route_case(case, "adaptive", "light", "strong", unavailable)
    assert result["actual"] == "UNCERTAIN"
    assert [call["requested_model"] for call in result["calls"]] == ["light", "strong"]
    assert usage_summary(result["calls"], {})["estimated_usd"] is None


def test_gate_blocks_new_unsafe_acceptance_and_refuses_label_drift():
    old, new = snapshot("heldout"), snapshot("heldout")
    target = next(row for row in new["cases"] if row["expected"] == "CONTRADICTED")
    target["actual"] = "SUPPORTED"
    result = compare(old, new, {"unsafe_acceptance": {"direction": "max", "threshold": 0, "max_regression": 0}})
    assert not result["passed"]
    assert result["new_unsafe_acceptances"] == [target["id"]]
    target["expected"] = "SUPPORTED"
    with pytest.raises(ValueError, match="Paired"):
        compare(old, new, {})


def test_zero_failures_have_nonzero_wilson_upper_bound():
    lower, upper = wilson95(0, 22)
    assert lower == 0
    assert 0.14 < upper < 0.16
    assert wilson95(0, 0) is None
