"""Bridge source-linked EvidenceGuard findings to BeyondMatch retrieval."""
from dataclasses import dataclass, field, replace
import json
from pathlib import Path
from beyondmatch.core.intelligence import evidence_graph, recommendations
from beyondmatch.core.matching import Candidate, Job, eligibility
from beyondmatch.core.onboarding import question_plan
import re

from beyondmatch.core.matching import relevance
from evidenceguard import DEMONSTRATION, evidence_profile, match_requirement, requirements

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
    qualification: str = ""
    artifacts: dict = field(default_factory=dict)


def score_findings(findings, mention=.25):
    weighted, total = 0., 0
    for finding in findings:
        if finding["kind"] != "technical":
            continue
        weight = 1 if finding["priority"] == "preferred" else 2
        value = {"documented": 1., "mentioned": mention}.get(finding["status"], 0.)
        weighted += weight * value
        total += weight
    return weighted / total if total else None


def retrieval_text(sources):
    categories = {"project", "academic-project", "personal-project", "industry-project",
                  "employment", "internship", "self-reported", "learning"}
    return re.sub(r"[.!?](?=\s|$)", "", " ".join(
        re.sub(r"^I\s+", "", source.quote, flags=re.I) if DEMONSTRATION.search(source.quote)
        else source.quote for source in sources if source.category in categories
    ))


def rank_profiles(job, profiles, method="evidence", evidence_weight=DEFAULT_EVIDENCE_WEIGHT, qualification="", alternative=""):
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
        documents.append(retrieval_text(sources))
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
                     "requirements": matches,
                     "clarify": [m["text"] for m in matches if m["kind"] == "technical"
                                 and m["status"] != "documented"],
                     "graph": artifact_links(reqs, matches, candidate.artifacts),
                     "qualification": qualification_check(candidate, qualification, alternative)})
    actual = method
    if semantic is None and method in {"semantic", "hybrid", "evidence"}:
        actual = "evidence + TF-IDF" if method == "evidence" else "TF-IDF fallback"
    return {"method": actual, "requested_method": method, "evidence_weight": evidence_weight,
            "candidates": sorted(rows, key=lambda row: (-row["score"], row["id"]))}


def artifact_links(reqs, matches, artifacts):
    if not artifacts:
        return []
    # Inspect only explicit symbols. Never submit source code for inference or execution.
    targets = {r["id"]: r["target"] for r in reqs if r["kind"] == "technical"}
    graph = evidence_graph(list(targets.values()), artifacts, semantic=False)
    by_id = {m["id"]: m for m in matches}
    for key, link in zip(targets, graph):
        link.update(requirement=key, resume_status=by_id[key]["status"],
                    sources=[s["id"] for s in by_id[key]["evidence"]])
    return graph


def qualification_check(profile, required, alternative):
    if not required.strip():
        return None
    value = profile.qualification.strip().casefold()
    person = Candidate(profile.id, "", "", (), value, 0, 0)
    rule = Job("rule", "", "", (), (), (required.strip().casefold(),), 0, 0, "", "", "")

    def outcome(job):
        if not value:
            return "unknown"
        return "review" if "Degree" in eligibility(person, job)[0] else "match"

    revised = replace(rule, equivalents=(alternative.strip().casefold(),))
    return {"original": outcome(rule), "with_alternative": outcome(revised)}


def catalog():
    attributes = [("Remote", "Pune", "Startup"), ("Hybrid", "Bengaluru", "Scale-up"),
                  ("On-site", "Mumbai", "Enterprise")]
    roles = [(Job(f"sample{i}", title, "", (), (), (), 0, 0, city, mode, stage), text)
             for i, ((title, text), (mode, city, stage)) in enumerate(zip(OPPORTUNITIES, attributes))]
    path = Path(__file__).parent / "beyondmatch/data/expanded/jobs.json"
    for record in json.loads(path.read_text(encoding="utf8")):
        job = Job(**record)
        text = "Required:\n" + "\n".join(job.essentials) + "\nPreferred:\n" + "\n".join(job.preferred)
        roles.append((job, text))
    return roles


def synthetic_opportunities(profile, preferences=None, skipped=(), expanded=False, *, strategy="adaptive"):
    roles = catalog()
    roles = roles[3:] if expanded else roles[:3]
    person = Candidate(profile.id, "", "", (), "", 0, 0, **(preferences or {}))
    sources = evidence_profile(profile.resume, profile.confirmed, profile.references)
    jobs, details, technical = [], {}, []
    for role, text in roles:
        matches = [match_requirement(req, sources) for req in requirements(text)]
        strength = score_findings(matches)
        technical.append(strength or 0.)
        # Project only preference metadata into BeyondMatch so unknown eligibility never filters a role.
        jobs.append(Job(role.id, role.title, "", (), (), (), 0, 0, role.location, role.mode, role.stage))
        details[role.id] = dict(title=role.title, description=role.description,
                                mode=role.mode, location=role.location, stage=role.stage,
                                requirements=matches, evidence=strength,
                                review_required=[m["id"] for m in matches if m["priority"] == "mandatory"
                                                 and m["status"] != "documented"])
    weights = (.75, 0., .25, 0.)
    rows = recommendations(person, jobs, weights, technical)
    plan = question_plan(person, jobs, weights, 3, technical=technical, skipped=skipped, strategy=strategy)
    return {"synthetic": True, "question": plan,
            "opportunities": [dict(details[row["id"]], id=row["id"], score=row["score"],
                                   preference=row["preference"]) for row in rows]}
