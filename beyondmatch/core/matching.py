"""Validated records, lexical and optional semantic retrieval, and scenario analysis."""
from collections import Counter
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import combinations
from math import log, sqrt
import os
import re


def terms(text):
    return re.findall(r"[a-z0-9][a-z0-9+#.-]*", text.casefold())


@dataclass(frozen=True)
class Candidate:
    id: str
    name: str
    description: str
    skills: tuple[str, ...]
    degree: str
    years: float
    project_years: float
    graduation: int | None = None
    salary: float | None = None
    location: str | None = None
    mode: str | None = None
    stage: str | None = None
    aspirations: str = ""
    learning: str = ""
    dealbreakers: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()

    @property
    def text(self):
        return " ".join((self.description, *self.skills))


@dataclass(frozen=True)
class Job:
    id: str
    title: str
    description: str
    essentials: tuple[str, ...]
    preferred: tuple[str, ...]
    degrees: tuple[str, ...]
    years: float
    budget: float
    location: str
    mode: str
    stage: str
    graduation: int | None = None
    equivalents: tuple[str, ...] = ()
    projects: bool = False
    flexible: tuple[str, ...] = ()

    def __post_init__(self):
        if self.years < 0 or self.budget < 0:
            raise ValueError("Experience and budget must be nonnegative.")

    @property
    def text(self):
        return " ".join((self.title, self.description, *self.essentials, *self.preferred))


def cosine(a, b):
    norm = sqrt(sum(v*v for v in a.values()) * sum(v*v for v in b.values()))
    return sum(v*b.get(k, 0) for k, v in a.items()) / norm if norm else 0.0


def lexical(query, documents):
    tokens = [Counter(terms(doc)) for doc in documents]
    frequency = Counter(word for doc in tokens for word in doc)
    size = len(tokens)
    def vector(counts):
        return {word: count * (1 + log((size + 1)/(frequency[word] + 1)))
                for word, count in counts.items()}
    query_vector = vector(Counter(terms(query)))
    return [cosine(query_vector, vector(doc)) for doc in tokens]


@lru_cache(maxsize=1)
def local_model():
    model_path = os.environ.get("BEYONDMATCH_MODEL")
    if not model_path or not os.path.isdir(model_path):
        return None
    try:
        if os.environ.get("BEYONDMATCH_BACKEND") == "onnx":
            from core.onnx_encoder import OnnxMiniLM
            return OnnxMiniLM(model_path)
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(model_path, local_files_only=True, trust_remote_code=False)
    except Exception:
        return None


@lru_cache(maxsize=1024)
def embedding(text):
    return local_model().encode(text, normalize_embeddings=True)


@lru_cache(maxsize=8)
def corpus_embeddings(documents):
    return local_model().encode(list(documents), normalize_embeddings=True, batch_size=32)


def relevance(query, documents, *, cache=True, semantic=True):
    keyword = lexical(query, documents)
    if not semantic or not local_model():
        return keyword, None
    try:
        if not documents:
            return keyword, []
        if not cache:
            vectors = local_model().encode([query, *documents], normalize_embeddings=True)
            return keyword, [max(0.0, float(vectors[0] @ vector)) for vector in vectors[1:]]
        vector = embedding(query)
        return keyword, (corpus_embeddings(tuple(documents)) @ vector).clip(0, 1).tolist()
    except Exception:
        return keyword, None


def eligibility(candidate, job):
    checks = {
        "Essential skills": set(job.essentials) <= set(candidate.skills),
        "Degree": not job.degrees or candidate.degree in (*job.degrees, *job.equivalents),
        "Experience": candidate.years >= job.years or
                      (job.projects and candidate.project_years >= job.years),
        "Graduation year": not job.graduation or candidate.graduation is None or
                           candidate.graduation >= job.graduation,
        "Compensation": candidate.salary is None or candidate.salary <= job.budget,
        "Dealbreaker": not ({job.mode, job.location, job.stage} & set(candidate.dealbreakers)),
    }
    unknown = []
    if candidate.salary is None:
        unknown.append("Compensation")
    if job.graduation and candidate.graduation is None:
        unknown.append("Graduation year")
    return [name for name, passed in checks.items() if not passed], unknown


def preferences(candidate, job):
    pairs = [(candidate.mode, job.mode), (candidate.location, job.location),
             (candidate.stage, job.stage)]
    known = [int(want == offer) for want, offer in pairs if want is not None]
    return sum(known)/len(known) if known else .5, len(pairs) - len(known)


def rank(job, candidates, pipeline="proposed", weights=(.55, .20, .20, .05)):
    kw, sem = relevance(job.text, [candidate.text for candidate in candidates],
                        semantic=pipeline not in {"keyword", "no semantics"})
    results = []
    for i, candidate in enumerate(candidates):
        blocks, unknown = eligibility(candidate, job)
        if blocks and pipeline in {"hybrid", "proposed", "no preferences", "no semantics"}:
            continue
        technical = kw[i]
        if sem is not None and pipeline not in {"keyword", "no semantics"}:
            technical = sem[i] if pipeline == "semantic" else (kw[i] + sem[i])/2
        pref, missing = preferences(candidate, job)
        coverage = len(set(job.preferred) & set(candidate.skills))/max(1, len(job.preferred))
        evidence = len(set(candidate.evidence) & set(job.essentials))/max(1, len(job.essentials))
        score = technical
        if pipeline in {"proposed", "no eligibility", "no preferences", "no semantics"}:
            parts = (technical, coverage, pref, evidence)
            active = (weights[0], weights[1], 0, weights[3]) if pipeline == "no preferences" else weights
            score = sum(value*weight for value, weight in zip(parts, active))/max(sum(active), 1e-9)
        results.append(dict(id=candidate.id, candidate=candidate.name, score=score,
                            technical=technical, preferred_coverage=coverage, preference=pref,
                            evidence_coverage=evidence, missing_preferences=missing,
                            failures=blocks, unknown=unknown, semantic_available=sem is not None))
    return sorted(results, key=lambda row: (-row["score"], row["id"]))


def scenarios(job, candidates, alternatives):
    original = rank(job, candidates)
    original_ids = {row["id"] for row in original}
    original_failures = {c.id: eligibility(c, job)[0] for c in candidates}
    setters = [key for key in ("budget", "equivalents", "projects") if key in job.flexible
               and key in alternatives and alternatives[key] != getattr(job, key)]
    results = []
    for size in range(len(setters) + 1):
        for keys in combinations(setters, size):
            revised = replace(job, **{key: alternatives[key] for key in keys})
            rows = rank(revised, candidates)
            added = {row["id"]: original_failures[row["id"]] for row in rows
                     if row["id"] not in original_ids}
            count = len(rows)
            results.append(dict(scenario=" + ".join(keys) or "Original", job=revised, rows=rows,
                                eligible=count, added=added, delta=count-len(original),
                                relevance=sum(row["technical"] for row in rows)/max(1,count),
                                preference=sum(row["preference"] for row in rows)/max(1,count),
                                known_salary_fit=sum(c.salary is not None and c.salary <= revised.budget
                                                     for c in candidates if c.id in {r["id"] for r in rows})/max(1,count),
                                budget=revised.budget, changes=size))
    def objectives(row):
        return (row["eligible"], row["relevance"], row["preference"], -row["budget"], -row["changes"])
    for row in results:
        target = objectives(row)
        row["pareto"] = not any(all(a >= b for a, b in zip(objectives(other), target)) and
                                objectives(other) != target for other in results)
    return results
