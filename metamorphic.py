"""Check explicit output relationships on paired synthetic transformations."""
import json
from pathlib import Path

from evidenceguard import analyze, evidence_profile, verify


ROOT = Path(__file__).resolve().parent / "evaluation"


def outcome(case, text):
    if case["task"] == "form":
        from form_benchmark import plan

        action = plan({"id": "field", "text": text}, case["context"], True)
        return [action.kind, action.value]
    if case["task"] == "match":
        result = analyze(text, case["context"])
        return sorted((item["text"], item["status"]) for item in result["matches"])
    if case["task"] == "requirement":
        return sorted(item["status"] for item in analyze(case["context"], text)["matches"])
    return verify(text, evidence_profile("Projects\n" + case["context"]), "E2")["verdict"]


def transform(case):
    before, after = (outcome(case, case[key]) for key in ("original", "changed"))
    if case["relationship"] == "same":
        if case["task"] == "form":
            passed = before == after == case["expected_action"]
        else:
            passed = before == after and all(status == "documented" for status in (
                [pair[1] for pair in before] if case["task"] == "match" else before))
    else:
        passed = before == "SUPPORTED" and after in {"CONTRADICTED", "INSUFFICIENT EVIDENCE"}
    return before, after, passed


def experiment(timed, arm):
    cases = json.loads((ROOT / "metamorphic.v1.json").read_text(encoding="utf-8"))
    entries = []
    for split in ("development", "heldout"):
        rows, totals = [], {"same": [0, 0], "flagged": [0, 0]}
        for case in cases:
            if case["partition"] != split:
                continue
            (before, after, passed), latency = timed(transform, case)
            totals[case["relationship"]][0] += passed
            totals[case["relationship"]][1] += 1
            rows.append(dict(id=case["id"], category=case["relationship"], source=case["original"],
                             draft=case["changed"], expected=case["relationship"], actual="Pass" if passed else "Fail",
                             reason=f"Original: {before!s}. Transformed: {after!s}.",
                             evidence=[str(case["context"])], latency_ms=latency))
        entries.append(dict(id=f"meta-{split}", name=f"Metamorphic tests · {split}",
                            description="Equivalent inputs must retain documented support. Changed facts must be explicitly flagged; abstention fails that check.",
                            arms=[arm("Relationship checks", rows, {
                                "Invariance pass rate": totals["same"], "Meaning-change detection": totals["flagged"],
                            })]))
    return entries
