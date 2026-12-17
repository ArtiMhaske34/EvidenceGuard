"""Preference elicitation and traceable, local evidence inspection."""
from dataclasses import replace
from pathlib import Path
import json
import re

from .matching import eligibility, preferences, relevance
from .evidence_checks import python_signals, symbol_matches

FIELDS = ("mode", "location", "stage")
SUFFIXES = {".txt", ".md", ".py", ".rst", ".ipynb"}
DEMO_ARTIFACT = {"synthetic-retrieval.py": """from fastapi import FastAPI

app = FastAPI()

@app.get("/search")
def search(query):
    return rag_retrieve(query)
"""}


def opportunity_relevance(candidate, jobs):
    docs = [j.text for j in jobs]
    keyword, semantic = relevance(candidate.text + " " + candidate.aspirations, docs)
    return [(a+b)/2 for a,b in zip(keyword, semantic)] if semantic is not None else keyword


def recommendations(candidate, jobs, weights, technical=None):
    if technical is None:
        technical = opportunity_relevance(candidate, jobs)
    rows = []
    for i, job in enumerate(jobs):
        blocks, unknown = eligibility(candidate, job)
        pref, missing = preferences(candidate, job)
        tech = technical[i]
        coverage = len(set(job.preferred) & set(candidate.skills))/max(1,len(job.preferred))
        evidence = len(set(candidate.evidence) & set(job.essentials))/max(1,len(job.essentials))
        score = sum(a*b for a,b in zip(weights, (tech, coverage, pref, evidence)))/max(sum(weights),1e-9)
        rows.append(dict(id=job.id, job=job.title, eligible=not blocks, score=score,
                         technical=tech, skills=coverage, preference=pref, evidence=evidence,
                         missing=missing, review=", ".join(blocks or unknown)))
    return sorted(rows, key=lambda row: (not row["eligible"], -row["score"], row["id"]))


def next_questions(candidate, jobs, weights, skipped=()):
    base = [r["id"] for r in recommendations(candidate, jobs, weights) if r["eligible"]]
    baseline_positions = {key: i for i, key in enumerate(base)}
    questions = []
    for field in FIELDS:
        if getattr(candidate, field) is not None or field in skipped:
            continue
        choices = sorted({getattr(job, field) for job in jobs if getattr(job,field)})
        impact = []
        for answer in choices:
            revised = replace(candidate, **{field: answer})
            rows = [r["id"] for r in recommendations(revised, jobs, weights) if r["eligible"]]
            impact.append(sum(abs(i-baseline_positions[key]) for i,key in enumerate(rows))/max(1,len(base)))
        if choices:
            questions.append(dict(field=field, options=choices, impact=sum(impact)/len(impact)))
    return sorted(questions, key=lambda question: -question["impact"])


def read_artifact(name, raw):
    suffix = Path(name).suffix.lower()
    if suffix not in SUFFIXES or len(raw) > 256_000:
        raise ValueError("Use text, Markdown, RST, Python or notebook files of up to 256 KB.")
    content = raw.decode("utf-8-sig")
    if suffix == ".ipynb":
        notebook = json.loads(content)
        content = "\n\n".join("".join(cell.get("source", [])) for cell in notebook["cells"])
    return content


def evidence_graph(claims, artifacts, self_reported=(), *, semantic=True):
    chunks = []
    for source, text in artifacts.items():
        imports, references, implementations = python_signals(text) if source.lower().endswith(".py") else (set(), {}, {})
        for i,line in enumerate(text.splitlines(), 1):
            if line.strip():
                kind = ("Import" if i in imports else "Implementation" if i in implementations
                        else "Reported result" if re.search(r"\b(measured|benchmark|test results)\b", line, re.I)
                        else "Documentation")
                chunks.append((source, i, line, kind, references.get(i, ()), implementations.get(i, ())))
    rows = []
    reported = {skill.casefold() for skill in self_reported}
    for claim in claims:
        kw, sem = relevance(claim, [item[2] for item in chunks], cache=False, semantic=semantic)
        mention = re.compile(r"(?<!\w)" + re.escape(claim) + r"(?!\w)", re.I)
        hits = []
        for i,(source,line,snippet,kind,reference,symbols) in enumerate(chunks):
            support = symbol_matches(claim, symbols)
            direct = bool(mention.search(snippet)) or support or symbol_matches(claim, reference)
            if direct or (sem is not None and sem[i] >= .45):
                limited = symbol_matches(claim, reference) or (
                    direct and kind == "Reported result" and
                    not re.search(r"\b(todo|planned|not|never|hypothetical)\b", snippet, re.I)
                )
                hits.append((support, direct, sem[i] if sem is not None else kw[i],
                             source, line, snippet, kind if support or kind != "Implementation" else "Mention", limited))
        hits.sort(reverse=True)
        status = ("Supported" if any(hit[0] for hit in hits)
                  else "Partially supported" if any(hit[7] for hit in hits)
                  else "Self-reported" if claim.casefold() in reported else "Insufficient information")
        rows.append(dict(claim=claim, status=status,
                         matches=[dict(source=h[3], line=h[4], snippet=h[5], kind=h[6],
                                       explicit=h[1], implementation_match=h[0]) for h in hits[:3]]))
    return rows
