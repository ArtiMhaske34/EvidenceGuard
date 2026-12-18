"""Offline, domain-separated tuning. No API calls. Synthetic data only."""
import csv
import json
from math import log2
from pathlib import Path
from random import Random
from statistics import mean

from beyondmatch.core.matching import Candidate, eligibility, lexical, local_model
from evidenceguard import evidence_profile, match_requirement, requirements
from recruitment import Profile, catalog, rank_profiles, retrieval_text, score_findings

ROOT = Path(__file__).parent
DATA = ROOT / "beyondmatch/data/expanded"
OUT = ROOT / "evaluation"


def render(record):
    # A skills list is not proof of project use. Preserve both original fields verbatim.
    return "Projects\n" + record["description"] + "\nSkills\n" + "\n".join(record["skills"])


def ndcg(order, grades, scores, k=5):
    def dcg(values):
        return sum((2**v-1)/log2(i+2) for i, v in enumerate(values[:k]))
    ideal = dcg(sorted(grades, reverse=True))
    if not ideal:
        return None
    # Expected DCG across all permutations of each equal-score group, including cutoff ties.
    value = 0
    start = 0
    while start < min(k, len(order)):
        end = start+1
        while end < len(order) and scores[order[end]] == scores[order[start]]:
            end += 1
        gain = mean(2**grades[i]-1 for i in order[start:end])
        value += gain*sum(1/log2(i+2) for i in range(start,min(end,k)))
        start = end
    return value/ideal


def stress():
    rows = []
    for skill in ("Python", "SQL", "AWS", "Kafka", "Docker", "Grafana", "Rust", "React"):
        base = f"Projects\nBuilt a dashboard using {skill}."
        versions = {"original": base, "first person": base.replace("Built", "I built"),
                    "passive": f"Projects\nA dashboard was built using {skill}.",
                    "line wrap": base.replace("using ", "using\n"),
                    "contact A": "Contact\nExample A\n"+base,
                    "contact B": "Contact\nExample B\n"+base}
        for variant, text in versions.items():
            result = rank_profiles("Required:\n"+skill, [Profile("A", text),
                Profile("B", "Skills\n"+skill), Profile("C", base)], method="evidence")
            order = [x["id"] for x in result["candidates"]]
            row = result["candidates"][order.index("A")]
            rows.append(dict(skill=skill, variant=variant, rank=order.index("A")+1,
                             evidence=row["evidence"], score=row["score"]))
    return rows


def run(augmented=False):
    model = local_model()
    if not model:
        raise RuntimeError("Configure local MiniLM before running this comparison")
    people = json.loads((DATA/"candidates.json").read_text())
    labels = json.loads((DATA/"provisional_labels.json").read_text())
    roles = catalog()[3:]
    resumes = [render(p) for p in people]
    if augmented:
        # Synthetic writing variation, independent of grades. Keep the unmodified arm for comparison.
        rng = Random(902)
        for i, person in enumerate(people):
            if person["skills"] and rng.random() < .4 and "introductory session" not in person["description"]:
                tool = rng.choice(person["skills"])
                resumes[i] += "\nPersonal Projects\nBuilt a practice project using " + tool + "."
    profiles = [evidence_profile(text) for text in resumes]
    docs = [retrieval_text(p) for p in profiles]
    queries = [requirements(text) for _, text in roles]
    texts = [" ".join(r["target"] for r in reqs if r["kind"] == "technical") for reqs in queries]
    vectors = model.encode(docs+texts, normalize_embeddings=True, batch_size=32)
    dense = (vectors[len(docs):] @ vectors[:len(docs)].T).clip(0, 1)
    assert dense.shape == (60, 300)
    weights = (0, .2, .35, .5, .65, .8, 1)
    mentions = (0, .25, .5, .75)
    splits = {"development": (range(40), range(200)), "heldout": (range(40,60), range(200,300)),
              "pooled": (range(60), range(300))}
    cache = {}
    for target in {r["target"] for group in queries for r in group}:
        req = requirements(target)[0]
        cache[target] = [match_requirement(req, profile)["status"] for profile in profiles]
    table = []
    packet = []
    rng = Random(4872)
    for j, (job, _) in enumerate(roles):
        for i in rng.sample(range(300), 8):
            packet.append([job.id, people[i]["id"], job.title, job.description, roles[j][1],
                           resumes[i], "", "", "", ""])
        findings = [[dict(r, status=cache[r["target"]][i]) for r in queries[j]] for i in range(300)]
        grades = [labels[job.id][p["id"]] for p in people]
        eligible = [0 if eligibility(Candidate(**p), job)[0] else grade for p, grade in zip(people, grades)]
        table.append((grades, eligible, {m:[score_findings(row,m) for row in findings] for m in mentions}))
    rng.shuffle(packet)
    with (OUT/("ranking-blind-augmented.csv" if augmented else "ranking-blind.csv")).open("w",encoding="utf8",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(["job","candidate","title","description","criteria","resume","reviewer",
                         "technical_grade_0_to_3","uncertainty","reason"])
        writer.writerows(packet)

    def evaluate(split, configs):
        jobs, ids = splits[split]
        results = {name: [] for name in configs}
        for j in jobs:
            lex = lexical(texts[j], [docs[i] for i in ids])
            sem = [float(dense[j,i]) for i in ids]
            hybrid = [(x+y)/2 for x,y in zip(lex,sem)]
            grades, eligible, ev = table[j]
            for name, (w,m) in configs.items():
                scores = lex if name == "lexical" else sem if name == "semantic" else [
                    (1-w)*x + w*ev[m][i] for x,i in zip(hybrid,ids)]
                order = sorted(range(len(ids)),key=lambda i: -scores[i])
                results[name].append(dict(job=roles[j][0].id,
                    technical=ndcg(order,[grades[i] for i in ids],scores),
                    eligible=ndcg(order,[eligible[i] for i in ids],scores),
                    top5=[people[ids[i]]["id"] for i in order[:5]]))
        return {name: dict(technical=mean(r["technical"] for r in rows),
                          eligible=mean(r["eligible"] for r in rows if r["eligible"] is not None),
                          eligible_jobs=sum(r["eligible"] is not None for r in rows), rows=rows)
                for name,rows in results.items()}

    grid = {f"{w}/{m}": (w,m) for w in weights for m in mentions}
    dev = evaluate("development",grid)
    best = max(grid,key=lambda key: (dev[key]["technical"],-abs(grid[key][0]-.65),-abs(grid[key][1]-.25)))
    methods = dict(lexical=(0,.25), semantic=(0,.25), hybrid=(0,.25),
                   default=(.65,.25), selected=grid[best])
    return dict(model=type(model).__name__, comparisons=18000, selected=best,
                development={k:v["technical"] for k,v in dev.items()},
                heldout=evaluate("heldout",methods), pooled=evaluate("pooled",methods),
                stress=stress(), statuses={s:sum(row.count(s) for row in cache.values())
                                          for s in sorted(set(sum(cache.values(),[])))})


if __name__ == "__main__":
    import sys
    augmented = "--augmented" in sys.argv
    result = run(augmented)
    from report_paths import rerun
    destination = rerun((OUT/("scale-augmented.json" if augmented else "scale.json")))
    destination.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result["selected"],result["statuses"])
    for key in ("heldout","pooled"):
        print(key,{k:(v["technical"],v["eligible"]) for k,v in result[key].items()})
