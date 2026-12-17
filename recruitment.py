"""Bridge source-linked EvidenceGuard findings to BeyondMatch retrieval."""
from dataclasses import dataclass, field
import re

from beyondmatch.core.matching import relevance
from evidenceguard import evidence_profile, match_requirement, requirements

DEFAULT_EVIDENCE_WEIGHT = .65
DEMO_JOB = "Required:\nAWS\nPreferred:\nPython"
DEMO = (
    {"id": "A", "resume": "Skills\nAWS\nPython"},
    {"id": "B", "resume": "Projects\nDeployed a lab dashboard using AWS.\nBuilt a Python ingestion script."},
    {"id": "C", "resume": "Projects\nCurrently learning AWS.\nBuilt a Python notebook."},
)
OPPORTUNITIES = (
    ("Cloud tools internship", DEMO_JOB),
    ("Application testing internship", "Required:\nPython\nPreferred:\nPlaywright"),
    ("Data tooling internship", "Required:\nSQL\nPreferred:\nPython"),
)


@dataclass(frozen=True)
class Profile:
    id: str
    resume: str
    confirmed: tuple = ()
    references: dict = field(default_factory=dict)


def score_findings(findings):
    weighted, total = 0., 0
    for finding in findings:
        if finding["kind"] != "technical":
            continue
        weight = 1 if finding["priority"] == "preferred" else 2
        value = {"documented": 1., "mentioned": .25}.get(finding["status"], 0.)
        weighted += weight * value
        total += weight
    return weighted / total if total else None


def rank_profiles(job, profiles, method="evidence", evidence_weight=DEFAULT_EVIDENCE_WEIGHT):
    if not 0 <= evidence_weight <= 1:
        raise ValueError("Evidence weight must be between zero and one.")
    if method not in {"lexical", "semantic", "hybrid", "evidence"}:
        raise ValueError("Unknown ranking method.")
    reqs = requirements(job)
    findings, documents = [], []
    for candidate in profiles:
        sources = evidence_profile(candidate.resume, candidate.confirmed, candidate.references)
        matches = [match_requirement(req, sources) for req in reqs]
        findings.append(matches)
        # Leave contact, education, and unclassified sections out of the retrieval corpus.
        safe_categories = {"project", "academic-project", "personal-project", "industry-project",
                           "employment", "internship", "self-reported", "learning"}
        documents.append(re.sub(r"[.!?](?=\s|$)", "", " ".join(
            source.quote for source in sources if source.category in safe_categories
        )))
    query = " ".join(req["target"] for req in reqs if req["kind"] == "technical")
    keyword, semantic = relevance(query, documents, cache=False, semantic=method != "lexical")
    rows = []
    for index, candidate in enumerate(profiles):
        matches = findings[index]
        evidence = score_findings(matches)
        dense = semantic[index] if semantic is not None else None
        retrieval = keyword[index]
        if dense is not None:
            retrieval = dense if method == "semantic" else (retrieval + dense)/2
        score = retrieval
        if method == "evidence" and evidence is not None:
            score = (1-evidence_weight)*retrieval + evidence_weight*evidence
        unresolved = [m["id"] for m in matches
                      if m["priority"] == "mandatory" and m["status"] != "documented"]
        rows.append({"id": candidate.id, "score": score, "lexical": keyword[index],
                     "semantic": dense, "evidence": evidence, "review_required": unresolved,
                     "requirements": matches})
    actual = method
    if semantic is None and method in {"semantic", "hybrid", "evidence"}:
        actual = "evidence + TF-IDF" if method == "evidence" else "TF-IDF fallback"
    return {"method": actual, "requested_method": method, "evidence_weight": evidence_weight,
            "candidates": sorted(rows, key=lambda row: (-row["score"], row["id"]))}


def synthetic_opportunities(profile):
    results = []
    for title, job in OPPORTUNITIES:
        row = rank_profiles(job, [profile], method="lexical")["candidates"][0]
        results.append({"title":title, "evidence":row["evidence"],
                        "requirements":row["requirements"], "review_required":row["review_required"]})
    return sorted(results, key=lambda row: -row["evidence"])
