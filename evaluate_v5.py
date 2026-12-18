"""Measure five paired arms without making additional network calls."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from time import perf_counter

from collect_v5 import ROOT, DIGEST, frozen
from evaluate import metrics
import evidenceguard as eg
from hybrid import hybrid, infer, MARGIN, THRESHOLD
from local_nli import MODEL, REVISION, predict


def measured(fn):
    start = perf_counter()
    result = fn()
    return result, (perf_counter() - start) * 1000


def summarize(rows):
    m = metrics(rows)
    m.update(network_calls=sum(r["requests"] for r in rows),
             provider_tokens=sum(r["tokens"] for r in rows), provider_cost=None,
             nli_pairs=sum(r["pairs"] for r in rows),
             outcomes=dict(Counter(r["outcome"] for r in rows)))
    return dict(metrics=m, cases=rows)


def evaluate(cases, recorded=None):
    arms = {"Rules": [], "NLI": [], "Rules + NLI": []}
    if recorded is not None:
        if len(recorded) != len(cases):
            raise ValueError("Incomplete checkpoint")
        arms = {"Rules": [], "NLI": [], "Gemini": [], "Rules + NLI": [], "Hybrid": []}
    for i, case in enumerate(cases):
        source, draft = case["source"], case["draft"]
        evidence = eg.evidence_profile("Projects\n" + source)
        if len(evidence) != 1 or evidence[0].quote != source:
            raise ValueError("Unexpected parsing")
        sid = evidence[0].id

        def add(name, actual, reason, elapsed, pairs=0, request=False):
            row = dict(case, actual=actual, reason=reason, latency_ms=elapsed, pairs=pairs,
                       requests=int(request), tokens=0, outcome="local")
            if request:
                row.update(outcome=outcome, tokens=call.get("usage", {}).get("totalTokenCount", 0))
                row["latency_ms"] += entry["latency_ms"]
            arms[name].append(row)

        base, ms = measured(lambda: eg.verify(draft, evidence, sid))
        add("Rules", base["verdict"], base["reason"], ms)
        (label, scores, note), ms = measured(lambda: infer(source, draft))
        if not scores or "unavailable" in note:
            raise RuntimeError("NLI inference failed")
        add("NLI", label, note, ms, len(scores))
        local, ms = measured(lambda: hybrid(draft, evidence, sid))
        add("Rules + NLI", local["verdict"], local["reason"], ms, len(local["nli"]))
        if recorded is None:
            continue
        entry = recorded[i]
        if any(entry[k] != v for k, v in case.items()) or entry["digest"] != DIGEST:
            raise ValueError("Checkpoint alignment failed")
        call = entry["provider"]
        ok = call["status"] == "validated"
        outcome = "validated" if ok else str(call.get("http_status", call["error"]))
        if ok:
            eg.validate_claims(call["claims"], draft, {sid: evidence[0]})
        elif entry["actual"] != "UNCERTAIN":
            raise ValueError("Provider failure must abstain")
        add("Gemini", entry["actual"], "Validated model verdict" if ok else "Provider failure " + outcome,
            0, request=True)

        def replay(*args):
            return call.get("claims", [])

        full, ms = measured(lambda: hybrid(draft, evidence, sid, True, replay))
        routed = full["mode"] == "model"
        reason = "Provider failure " + outcome if routed and not ok else full["reason"]
        add("Hybrid", full["verdict"], reason, ms, len(full["nli"]), routed)
    return {k: summarize(v) for k, v in arms.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    checkpoint = ROOT / "live-v5.jsonl"
    recorded = [json.loads(line) for line in checkpoint.read_text().splitlines()]
    _, cold = measured(lambda: predict("A desk.", "A chair."))
    report = dict(created=datetime.now(timezone.utc).isoformat(), model=MODEL, revision=REVISION,
                  provider=sorted(set(x["model"] for x in recorded)), cold_ms=cold, threshold=THRESHOLD,
                  margin=MARGIN, sha256=DIGEST, labels="author-generated synthetic, no human validation",
                  frozen=evaluate(frozen(), recorded))
    for name in ("regression", "stress", "development"):
        original = json.loads((ROOT / "verifier-stress-4.json").read_text())[name]["cases"]
        inputs = [dict(id=c.get("id", f"S{i:02}"), category=c.get("category", name),
                       source=c["source"], draft=c["draft"], expected=c["expected"])
                  for i, c in enumerate(original, 1)]
        report[name] = evaluate(inputs)["Rules + NLI"]
    with open(args.output, "x", encoding="utf8") as out:
        json.dump(report, out, indent=2, ensure_ascii=False)
        out.write("\n")
    for k, v in report["frozen"].items():
        m = v["metrics"]
        print(k, m["counts"], m["exact_verdict"], m["network_calls"], m["outcomes"])
