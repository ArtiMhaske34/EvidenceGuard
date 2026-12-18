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
    conditions: dict = field(default_factory=dict)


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
        else source.quote for source in sources if source.category in categories and not source.reference.get('ocr_line')
    ))


def project_text(sources):
    return retrieval_text([s for s in sources if s.category not in {"self-reported", "learning"}
                           and not s.reference.get("ocr_line")])


def attributed_text(sources):
    """Keep project statements separate from training and descriptions of other people's work."""
    parts = []
    for source in sources:
        if not project_text([source]):
            continue
        for sentence in re.split(r"(?<=[.!?;])\s+",source.quote):
            if re.search(r"\b(?:shadowed|observed others|attended|currently learning|no project experience)\b",
                         sentence,re.I):
                continue
            if re.search(r"\b(?:they|engineers|colleagues|team members|others)\s+(?:were|are|did|built|implemented)\b",
                         sentence,re.I):
                continue
            parts.append(sentence)
    return " ".join(parts)


def contextual_document(sources):
    project = attributed_text(sources)
    skills = retrieval_text([s for s in sources if s.category == "self-reported"
                             and not s.reference.get("ocr_line")])
    return " ".join(filter(None, (project, skills)))


def context_factor(sources):
    # A documented contradiction should not dominate simply by repeating every tool.
    # Leave unknown backgrounds untouched. This is a review heuristic, not a probability.
    if not attributed_text(sources) and any(
        re.search(r"\bno (?:project|practical|hands-on) experience[.!]?\s*$",
                  source.quote, re.I)
        for source in sources if source.category in {"project", "personal-project", "academic-project",
                                                     "self-reported", "learning"} and
        not source.reference.get("ocr_line")
    ):
        return .25
    return 1.


def contextual_query(context, skills):
    return (context.strip() + " " + skills).strip()


def constraint_review(role, person):
    """Only explicit conflicts change order. Missing values stay in the review queue."""
    conflicts, unknown = [], []
    for key, label, compare in (
        ("years", "Experience", lambda want, have: have >= want),
        ("budget", "Compensation", lambda budget, minimum: minimum <= budget),
        ("mode", "Work mode", lambda offered, blocked: offered not in blocked),
        ("location", "Location", lambda offered, blocked: offered not in blocked),
        ("stage", "Company stage", lambda offered, blocked: offered not in blocked),
    ):
        if role.get(key) is None:
            continue
        if person.get(key) is None:
            unknown.append(label)
        elif not compare(role[key], person[key]):
            conflicts.append(label)
    return {"conflicts": conflicts, "unknown": unknown}


def review_score(technical, review):
    # Stable two-tier sorting without dropping anyone or treating missing data as failure.
    return technical - (2 if review["conflicts"] else 0)


def rank_profiles(job, profiles, method="evidence", evidence_weight=DEFAULT_EVIDENCE_WEIGHT,
                  qualification="", alternative="", *, context="", role=None, prioritize=False):
    if not 0 <= evidence_weight <= 1:
        raise ValueError("Evidence weight must be between zero and one.")
    if method not in {"lexical", "semantic", "hybrid", "evidence"}:
        raise ValueError("Unknown ranking method.")
    reqs = requirements(job)
    findings, documents, projects, factors = [], [], [], []
    for candidate in profiles:
        sources = evidence_profile(candidate.resume, candidate.confirmed, candidate.references)
        matches = [match_requirement(req, sources) for req in reqs]
        findings.append(matches)
        factors.append(context_factor(sources) if context else 1.)
        # Exact duplicated lines should not gain TF-IDF weight through repetition.
        unique = {(" ".join(s.quote.casefold().split()), s.category): s for s in sources
                  if not s.reference.get("ocr_line")}
        documents.append(retrieval_text(unique.values()))
        projects.append(contextual_document(list(unique.values())) if context else '')
    query = " ".join(req["target"] for req in reqs if req["kind"] == "technical")
    keyword, semantic = relevance(query, documents, cache=False, semantic=method != "lexical" and not context)
    if context and method != "lexical":
        _, semantic = relevance(contextual_query(context, query), projects, cache=False)
        if semantic is not None:
            semantic = [min(1., value) if text.strip() else 0. for value, text in zip(semantic, projects)]
    rows = []
    for index, candidate in enumerate(profiles):
        matches = findings[index]
        evidence = score_findings(matches)
        raw = semantic[index] if semantic is not None else None
        dense = raw*factors[index] if raw is not None else None
        retrieval = keyword[index]
        if dense is not None:
            retrieval = dense if method == "semantic" else (retrieval + dense)/2
        score = retrieval
        if method == "evidence" and evidence is not None:
            score = (1-evidence_weight)*retrieval + evidence_weight*evidence
        unresolved = [m["id"] for m in matches
                      if m["priority"] == "mandatory" and m["status"] != "documented"]
        review = constraint_review(role or {}, candidate.conditions)
        rows.append({"conditions": review, "id": candidate.id, "score": score, "lexical": keyword[index],
                     "raw_semantic": raw, "context_factor": factors[index] if raw is not None else 1.,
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
            "context_used": bool(context and semantic is not None), "prioritize": prioritize,
            "candidates": sorted(rows, key=lambda row: (
                -review_score(row["score"], row["conditions"]) if prioritize else -row["score"], row["id"]))}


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
