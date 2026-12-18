"""Small retrieval perturbation checks, not an estimate of hiring quality."""
import json
from pathlib import Path
from recruitment import Profile, rank_profiles


def run():
    rows = []
    for name, text, refs in [
        ("original", "Skills\nSQL\nPython", {}),
        ("repeated", "Skills\nSQL\nPython" + "\nSQL" * 12, {}),
        ("scan only", "Skills\nSQL\nPython", {"2": {"ocr_line": 2}, "3": {"ocr_line": 3}}),
    ]:
        profiles = [Profile("A", text, references=refs), Profile("B", "Projects\nBuilt a SQL index.")]
        report = rank_profiles("Required:\nSQL", profiles, method="lexical")
        rows.append(dict(variant=name, scores={c["id"]: c["score"] for c in report["candidates"]},
                         order=[c["id"] for c in report["candidates"]]))
    return rows


if __name__ == "__main__":
    with Path("evaluation/ranking-v5.json").open("x") as out:
        json.dump(run(), out, indent=2)
        out.write("\n")
