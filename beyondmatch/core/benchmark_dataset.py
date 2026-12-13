"""Expanded scenario catalog and provisional, scenario-authored judgments."""
from dataclasses import replace
from random import Random

from core.dataset import DOMAINS, LOCATIONS, MODES, STAGES
from core.matching import Candidate, Job

VERSION = "synthetic-2"
# Each domain uses different vocabulary in the job brief and the project narrative.
TRACKS = (
    ("answer employee questions with cited passages", "indexed manuals and returned answers with page references",
     "ran a support ticket triage queue", "reranking"),
    ("model canonical revenue measures", "reconciled billing records into finance aggregates",
     "tracked finance meeting actions", "lineage"),
    ("recover production services after outages", "restored container workloads using repeatable provisioning",
     "coordinated incident calls", "observability"),
    ("make product signup usable with assistive technology", "shipped keyboard navigation and screen-reader cues",
     "scheduled interviews for a redesign", "accessibility"),
    ("detect regressions before releases", "automated repeatable journeys and isolated flaky assertions",
     "attended release planning", "test design"),
    ("keep overnight ingestion reliable", "replayed failed partition writes and checkpointed batches",
     "tracked vendor delivery dates", "orchestration"),
)
VARIANTS = (
    ("first release", "shipping a first release"), ("migration", "migrating a legacy system"),
    ("internal tools", "building an internal tool"), ("incident recovery", "handling incident recovery"),
    ("pilot", "running a limited pilot"), ("scale-up", "supporting a scale-up"),
    ("audit", "preparing an audit"), ("maintenance", "maintaining an inherited system"),
    ("partner rollout", "rolling out to partners"), ("cost reduction", "reducing operating costs"),
)
CASES = (
    ("direct", 3), ("paraphrase", 3), ("transfer", 1), ("prototype", 2),
    ("coordinator", 0), ("budget conflict", 3), ("project-only", 3),
    ("unknown", 3), ("dealbreaker", 3), ("tool-only", 0),
)


def expanded():
    rng = Random(19219)
    candidates, jobs, profiles, job_domains = [], [], {}, {}
    for d, ((title, skills, _), (need, project, admin, specialty)) in enumerate(zip(DOMAINS, TRACKS)):
        tools = tuple(skills.split(","))
        for j, (brief, _) in enumerate(VARIANTS):
            key = f"BJ{d*10+j+1:03}"
            jobs.append(Job(
                key, f"{title} · {brief}", f"Own the delivery to {need} during {brief}.",
                tools if j % 3 != 1 else (), ("git", specialty),
                ("Computer Science",) if j % 5 == 0 else (),
                (2, 0, 1, 4, 2)[j % 5], (12, 16, 20, 14)[j % 4],
                rng.choice(LOCATIONS), rng.choice(MODES), rng.choice(STAGES),
                graduation=2020 if j % 7 == 0 else None,
                equivalents=("Electronics",) if j == 5 else (),
                projects=j % 4 == 1, flexible=("budget", "projects", "equivalents"),
            ))
            job_domains[key] = d
        for i in range(50):
            key = f"BC{d*50+i+1:03}"
            case, grade = CASES[i % len(CASES)]
            _, context = VARIANTS[(i//len(CASES) + d) % len(VARIANTS)]
            adjacent = TRACKS[(d+1) % len(TRACKS)][1]
            description = f"I {project} while {context}."
            toolkit = (*tools, "git", specialty) if i % 2 else tools
            years = rng.choice((1.0, 2.0, 3.0, 5.0, 7.0))
            degree = rng.choice(("Computer Science", "Electronics", "Mathematics", "Diploma", "Other"))
            salary = rng.choice((8, 10, 12, 15, 18, 20))
            graduation = rng.choice((2016, 2019, 2021, 2023, 2025))
            project_years = rng.choice((0., .5, 1.5, 3.))
            mode, location, stage = rng.choice(MODES), rng.choice(LOCATIONS), rng.choice(STAGES)
            blocks = ()
            if case == "paraphrase":
                toolkit = ("git",)
                description += " I designed the workflow and debugged failures with real inputs."
            elif case == "transfer":
                toolkit = (tools[0], "git")
                description = f"I {adjacent}. I then shadowed a team learning to {need}."
            elif case == "prototype":
                toolkit = tools[:2]
                description = f"I built a proof of concept and {project} on a small test sample."
            elif case == "coordinator":
                toolkit = ()
                description = f"I {admin}. The engineers were responsible for the work to {need}."
            elif case == "budget conflict":
                salary = 28
            elif case == "project-only":
                years, project_years, degree = 0., 3., "Electronics"
            elif case == "unknown":
                mode, salary, graduation = None, None, None
            elif case == "dealbreaker":
                blocks = (MODES[(MODES.index(mode)+1)%len(MODES)],)
            elif case == "tool-only":
                description = f"I attended an introductory session for {', '.join(tools)} and have no project experience."
                years, project_years = 0., 0.
            candidates.append(Candidate(
                key, f"Synthetic profile {key}", description, toolkit, degree, years, project_years,
                graduation, salary, location, mode, stage,
                aspirations=f"Interested in {title.lower()} responsibilities." if i % 3 == 0 else "",
                dealbreakers=blocks,
            ))
            profiles[key] = (d, grade, case)
    labels = {}
    for job in jobs:
        domain = job_domains[job.id]
        labels[job.id] = {
            key: grade if track == domain else int(case == "transfer" and (track+1)%len(TRACKS) == domain)
            for key,(track,grade,case) in profiles.items()
        }
    return candidates, jobs, labels


def review_packet(candidates, jobs, per_job=16):
    """Reproducible blind sample. No machine rankings or provisional grades in the packet."""
    rng = Random(6173)
    _, _, provisional = expanded()
    titled = {job.id: job for job in jobs}
    candidate_by_id = {candidate.id: candidate for candidate in candidates}
    rows = []
    for job_id, job in titled.items():
        grades = provisional[job_id]
        positive = [key for key in candidate_by_id if grades[key] > 0]
        zero = [key for key in candidate_by_id if grades[key] == 0]
        n = per_job//2
        sample = rng.sample(positive, min(n,len(positive))) + rng.sample(zero, min(per_job-n,len(zero)))
        rng.shuffle(sample)
        for key in sample:
            c = candidate_by_id[key]
            rows.append({"job_id":job_id, "job_title":job.title, "job_description":job.description,
                         "technical_tools":", ".join(job.essentials),
                         "candidate_id":key, "candidate_description":c.description,
                         "candidate_tools":", ".join(c.skills), "technical_grade":"",
                         "reviewer_id":"", "reason":""})
    return rows
