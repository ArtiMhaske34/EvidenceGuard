"""Keep rules-v3 regression and authored challenge cases separate from historical records."""
import json
from evaluate import ROOT, run, metrics
from evidenceguard import VERIFIER_VERSION, evidence_profile, verify
from time import perf_counter

CASES = [
    ("Tested a service.", "Tested a service with Axum.", "INSUFFICIENT EVIDENCE"),
    ("Prepared reports.", "Prepared reports for 650 users.", "INSUFFICIENT EVIDENCE"),
    ("Studied Actix.", "Integrated Actix into a server.", "INSUFFICIENT EVIDENCE"),
    ("Ran audits weekly.", "Ran audits monthly.", "CONTRADICTED"),
    ("Did not install FreeBSD.", "Installed FreeBSD.", "CONTRADICTED"),
    ("Used 32 GB.", "Used 32 MB.", "CONTRADICTED"),
    ("Instrumented the worker with Jaeger.", "Added Zipkin instrumentation to the worker.", "INSUFFICIENT EVIDENCE"),
    ("Reviewed a migration.", "Owned the migration and trained two teams.", "INSUFFICIENT EVIDENCE"),
    ("Instrumented the worker with Jaeger.", "Added Jaeger instrumentation to the worker.", "SUPPORTED"),
    ("Wrote a queue.", "Authored a queue.", "SUPPORTED"),
    ("Built a CLI.", "Created a CLI.", "SUPPORTED"),
    ("Reduced workload by 7%.", "Reduced workload by 7%.", "SUPPORTED"),
]


def evaluate():
    rows = []
    for source, draft, expected in CASES:
        start = perf_counter()
        result = verify(draft,evidence_profile(source),"E1")
        rows.append(dict(source=source,draft=draft,expected=expected,actual=result["verdict"],
                         latency_ms=1000*(perf_counter()-start)))
    return dict(version=VERIFIER_VERSION, regression=run("heldout"), development=run("development"),
                challenge=dict(cases=rows,metrics=metrics(rows)))


if __name__ == "__main__":
    report = evaluate()
    from report_paths import rerun
    destination = rerun((ROOT/("reliability-v"+VERIFIER_VERSION.split("-")[-1]+".json")))
    destination.write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(report["challenge"]["metrics"]["counts"])
