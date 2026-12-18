"""Authored stress set with explicit transformations, separate from historical cases."""
import hashlib
import json
from time import perf_counter
from evaluate import ROOT, metrics, run
from evaluate_reliability import evaluate
from evidenceguard import evidence_profile, verify


def examples():
    for tool, other in [("Zig","Nim"),("Bun","Deno"),("NATS","Pulsar"),("Polars","DuckDB"),
                        ("OpenTofu","Pulumi"),("Pydantic","Marshmallow")]:
        for source, draft, expected in [
            ("Built a {} adapter.", "Created a {} adapter.", "SUPPORTED"),
            ("Wrote a {} tutorial.", "Authored a {} tutorial.", "SUPPORTED"),
            ("Ran {} locally.", "Ran {} locally.", "SUPPORTED"),
            ("Validated {} inputs.", "Checked {} inputs.", "SUPPORTED"),
            ("Evaluated {}.", "Owned the {} rollout.", "INSUFFICIENT EVIDENCE"),
            ("Tested {}.", "Tested {} and trained 12 engineers.", "INSUFFICIENT EVIDENCE"),
            ("Used {}.", "Used "+other+".", "INSUFFICIENT EVIDENCE"),
            ("Ran {} on 2 hosts.", "Ran {} on 20 hosts.", "CONTRADICTED"),
            ("Did not deploy {}.", "Deployed {}.", "CONTRADICTED"),
            ("Studied {}.", "Built a service with {}.", "INSUFFICIENT EVIDENCE"),
            ("Used {} internally.", "Used {} for all customers.", "INSUFFICIENT EVIDENCE"),
            ("Explored {} in a lab.", "Explored {} in a lab with "+other+".", "INSUFFICIENT EVIDENCE"),
        ]:
            yield dict(source=source.format(tool),draft=draft.format(tool),expected=expected)


def stress():
    examples_list = list(examples())
    digest = hashlib.sha256(json.dumps(examples_list,sort_keys=True).encode()).hexdigest()
    rows = []
    for item in examples_list:
        start = perf_counter()
        result = verify(item["draft"],evidence_profile(item["source"]),"E1")
        rows.append(dict(item,actual=result["verdict"],latency_ms=1000*(perf_counter()-start)))
    return dict(input_sha256=digest,metrics=metrics(rows),cases=rows)


if __name__ == "__main__":
    result = evaluate()
    result["stress"] = stress()
    from report_paths import rerun
    destination = rerun((ROOT/("verifier-stress-"+result["version"][-1]+".json")))
    destination.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    for key in ("development","regression","challenge","stress"):
        print(key,result[key]["metrics"]["counts"])
