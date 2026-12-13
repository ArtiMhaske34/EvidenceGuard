"""BeyondMatch Streamlit entry point."""
from dataclasses import asdict, replace
from pathlib import Path
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.dataset import LOCATIONS, MODES, STAGES, VERSION, demo, export_records, import_records
from core.onboarding import onboarding, question_plan
from core.benchmark_dataset import VERSION as EXPANDED_VERSION, expanded
from core.evaluation import LABELS, evaluate
from core.intelligence import DEMO_ARTIFACT, FIELDS, evidence_graph, read_artifact, recommendations
from core.matching import Candidate, Job, eligibility, local_model, scenarios
from panels import business_panel

st.set_page_config(page_title="BeyondMatch | Recruitment Lab", page_icon="◈", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1180px; padding-top: 3rem; padding-bottom: 4rem}
[data-testid="stSidebar"] {border-right: 1px solid #27364d}
[data-testid="stMetric"] {background: #152238; border: 1px solid #2c3d58; border-radius: 12px; padding: 1rem}
h1 {letter-spacing: -0.045em} h2 {letter-spacing: -0.025em}
</style>
""", unsafe_allow_html=True)

PAGES = ("Executive Overview", "Match Reversal Engine", "Opportunity DNA", "EvidenceGraph",
         "Evaluation Lab", "Growth Intelligence", "AI Economics", "Competitor Intelligence",
         "Engineering Journal", "Strategic Roadmap")
state = st.session_state
if "candidates" not in state:
    state.candidates, state.jobs = demo()
    state.active_job = state.jobs[0]
    state.person = "C02"
    state.dataset_version = VERSION
    state.weights = (.55, .20, .20, .05)
    state.page = PAGES[0]


def jump(page):
    state.page = page


def json_download(label, value, filename):
    st.download_button(label, json.dumps(value, default=asdict, indent=2), filename,
                       "application/json")


def values(text):
    return tuple(dict.fromkeys(item.strip() for item in text.split(",") if item.strip()))


def table(rows):
    st.dataframe(pd.DataFrame(rows), hide_index=True)


def candidate_picker():
    candidates = {c.id: c for c in state.candidates}
    if not candidates:
        st.info("Load a dataset containing candidates to continue.")
        return None
    ids = list(candidates)
    chosen = st.selectbox("Candidate", ids, index=ids.index(state.person) if state.person in candidates else 0,
                          format_func=lambda key: f"{candidates[key].name} · {key}")
    state.person = chosen
    return candidates[chosen]


def update_candidate(candidate):
    state.candidates = [candidate if c.id == candidate.id else c for c in state.candidates]


def overview():
    st.markdown("### Recruitment research workspace")
    st.write("Technical fit is only one part of a viable introduction. BeyondMatch explores how employer-approved "
             "requirement changes, candidate preferences and source-linked project evidence change who gets considered.")
    left, middle, right = st.columns(3)
    left.metric("Synthetic candidates", 30)
    middle.metric("Synthetic jobs", 30)
    right.metric("Research modules", 10)
    start, details = st.columns([1, 2])
    start.button("Start guided demo", type="primary", on_click=jump, args=(PAGES[1],))
    details.caption("Begin with an Applied AI Engineer role and test two alternate qualification policies.")
    st.subheader("How the workspace connects")
    st.graphviz_chart('''digraph flow {
      rankdir=LR; node [shape=box style=rounded];
      "Executive Overview" -> "Match Reversal" -> "Opportunity DNA" -> "EvidenceGraph" -> "Evaluation Lab";
      "Evaluation Lab" -> {"AI Economics" "Growth Intelligence" "Engineering Journal"};
      {"Competitor Intelligence" "AI Economics" "Growth Intelligence" "Engineering Journal"} -> "Strategic Roadmap";
    }''')
    st.info("All default records are synthetic. Use the workspace for research and human review.")


def reversal():
    st.write("Compare the original brief with alternatives the employer explicitly approves.")
    jobs = {job.id: job for job in state.jobs}
    if not jobs:
        st.info("No jobs loaded.")
        return
    key = st.selectbox("Hiring brief", list(jobs), format_func=lambda key: jobs[key].title)
    source = jobs[key]
    if st.button("Reset brief controls"):
        state.reversal_revision = state.get("reversal_revision", 0)+1
        st.rerun()
    with st.container(key=f"brief_{key}_{state.get('reversal_revision',0)}"):
        # Widget keys include the brief and revision because Streamlit retains state across reruns.
        def widget(name):
            return f"{key}_{state.get('reversal_revision',0)}_{name}"
        with st.expander("Edit original brief"):
            title = st.text_input("Job title", source.title, key=widget("title"))
            description = st.text_area("Job description", source.description, key=widget("description"))
            a,b = st.columns(2)
            essentials = values(a.text_input("Essential skills", ", ".join(source.essentials), key=widget("essential")))
            preferred = values(b.text_input("Preferred skills", ", ".join(source.preferred), key=widget("preferred")))
            degrees = values(a.text_input("Accepted degrees", ", ".join(source.degrees), key=widget("degrees")))
            years = a.number_input("Minimum professional years", min_value=0., value=float(source.years), key=widget("years"))
            budget = b.number_input("Original salary budget (₹ LPA)", min_value=0., value=float(source.budget), key=widget("budget"))
            graduation = b.number_input("Earliest graduation year (0 disables)", 0, 2200,
                                        source.graduation or 0, key=widget("year"))
            location = a.text_input("Work location", source.location, key=widget("location"))
            mode = b.text_input("Work mode", source.mode, key=widget("mode"))
        job = replace(source, title=title, description=description, essentials=tuple(s.lower() for s in essentials),
                      preferred=tuple(s.lower() for s in preferred), degrees=degrees, budget=budget,
                      years=years, graduation=graduation or None, location=location, mode=mode)
        options = {"equivalents": "Equivalent degrees", "projects": "Equivalent project experience",
                   "budget": "Salary budget"}
        approved = st.multiselect("Employer-approved flexible requirements",
                                  [key for key in options if key in source.flexible],
                                  format_func=options.get, key=widget("approved"))
        alternatives = {}
        if "equivalents" in approved:
            approved_degrees = values(st.text_input("Equivalent degree categories", "Electronics",
                                                    key=widget("equivalents")))
            alternatives["equivalents"] = tuple(dict.fromkeys((*job.equivalents, *approved_degrees)))
        if "projects" in approved:
            alternatives["projects"] = True
            st.caption("Relevant project years count toward the eligibility threshold under this scenario.")
        if "budget" in approved:
            alternatives["budget"] = st.slider("Alternative salary budget (₹ LPA)", float(budget), budget+20.,
                                               budget+3., key=widget("revised"))
        scoped = replace(job, flexible=tuple(approved))
        results = scenarios(scoped, state.candidates, alternatives)
        comparison = [{key: value for key,value in row.items() if key not in {"job","rows","added"}}
                      for row in results]
        selected = st.selectbox("Scenario to inspect", range(len(results)), index=len(results)-1,
                                format_func=lambda i: results[i]["scenario"], key=widget("scenario"))
        original, revised = results[0], results[selected]
        state.active_job = revised["job"]
        columns = st.columns(3)
        columns[0].metric("Original pool", original["eligible"])
        columns[1].metric("Scenario pool", revised["eligible"], f'{revised["delta"]:+d}')
        columns[2].metric("Scenario budget", f'₹{revised["budget"]:g} LPA')
        st.bar_chart(pd.DataFrame(comparison).set_index("scenario")["eligible"], horizontal=True)
        table(comparison)
        st.caption("Pareto scenarios are undominated across pool size, relevance, preference fit, budget and edit count. "
                   "Known salary fit is the share of eligible candidates with a confirmed expectation within budget.")
        pipeline = len(state.candidates)
        remaining = list(state.candidates)
        waterfall = [{"constraint": "Starting pool", "remaining": pipeline, "removed": 0}]
        checks = ("Essential skills", "Degree", "Experience", "Graduation year", "Compensation", "Dealbreaker")
        for check in checks:
            filtered = [c for c in remaining if check not in eligibility(c, scoped)[0]]
            waterfall.append({"constraint": check, "remaining": len(filtered), "removed": len(remaining)-len(filtered)})
            remaining = filtered
        st.subheader("Original constraint waterfall")
        st.plotly_chart(go.Figure(go.Waterfall(
            x=[row["constraint"] for row in waterfall] + ["Eligible"],
            y=[pipeline] + [-row["removed"] for row in waterfall[1:]] + [0],
            measure=["absolute"] + ["relative"] * len(checks) + ["total"],
        )))
        table(waterfall)
        before, after, explanation = st.tabs(["Original ranking", "Scenario ranking", "Newly eligible"])
        with before:
            table(original["rows"])
        with after:
            table(revised["rows"])
        with explanation:
            if revised["added"]:
                table([{"id": cid, "original exclusions": ", ".join(blocks)}
                       for cid,blocks in revised["added"].items()])
                state.person = st.selectbox("Candidate to inspect next", list(revised["added"]))
            else:
                st.info("This scenario adds no candidates.")
            st.json({"original": asdict(original["job"]), "scenario": asdict(revised["job"])}, expanded=False)
        json_download("Export scenarios", results, "scenarios.json")
        st.button("Continue to Opportunity DNA", on_click=jump, args=(PAGES[2],))


def opportunity():
    candidate = candidate_picker()
    if candidate is None:
        return
    jobs = [state.active_job if job.id == state.active_job.id else job for job in state.jobs]
    st.caption(f"Active hiring scenario · {state.active_job.title}")
    with st.expander("Edit candidate profile"):
        record = asdict(candidate)
        record.pop("evidence")
        with st.form(f"profile-{candidate.id}"):
            raw = st.text_area("Candidate record (JSON)", json.dumps(record, indent=2), height=270)
            if st.form_submit_button("Save profile"):
                try:
                    updated, = import_records(f"[{raw}]".encode(), "json", Candidate)
                    update_candidate(replace(updated, id=candidate.id, evidence=candidate.evidence))
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))
    with st.expander("Ranking weights"):
        state.weights = tuple(st.slider(label, 0., 1., value, key=f"weight-{i}")
                              for i,(label,value) in enumerate(zip(
                                  ("Technical", "Preferred skills", "Preference", "Evidence"), state.weights)))
    st.bar_chart({label: int(getattr(candidate,label) is not None) for label in FIELDS})
    rows = recommendations(candidate, jobs, state.weights)
    history_key = f"history-{candidate.id}"
    skipped_key = f"skipped-{candidate.id}"
    baseline = state.get(history_key)
    if baseline:
        before = {row["id"]: i for i,row in enumerate(baseline,1)}
        for i,row in enumerate(rows,1):
            row["previous rank"] = before.get(row["id"])
            row["positions gained"] = before[row["id"]]-i if row["id"] in before else None
    table(rows)
    question = question_plan(candidate, jobs, state.weights, 5, skipped=state.get(skipped_key, ()))
    if question["field"]:
        st.subheader(f'Which {question["field"]} do you prefer?')
        st.caption(f'This question leaves the least expected uncertainty about the top five. '
                   f'Fixed order would ask {question["fixed_field"]}. Simulated answers are equally likely.')
        answer = st.selectbox("Preference", question["options"], key=f"answer-{candidate.id}-{question['field']}")
        a,b,c = st.columns(3)
        if a.button("Save answer"):
            state[history_key] = rows
            update_candidate(replace(candidate, **{question["field"]: answer}))
            st.rerun()
        if b.button("Skip question"):
            state[skipped_key] = (*state.get(skipped_key,()), question["field"])
            st.rerun()
    else:
        st.info("No further questions are needed for the current shortlist. You can still edit your preferences.")
    if st.button("Reset soft preferences"):
        state.pop(history_key, None)
        state.pop(skipped_key, None)
        update_candidate(replace(candidate, mode=None, location=None, stage=None))
        st.rerun()
    st.button("Continue to EvidenceGraph", on_click=jump, args=(PAGES[3],))


def evidence():
    candidate = candidate_picker()
    if candidate is None:
        return
    st.caption("Uploads stay within this app session. Candidate and reviewer can correct the claims or replace the sources.")
    claims = values(st.text_input("Skill claims", ", ".join(candidate.skills), key=f"claims-{candidate.id}"))
    demo_data = state.dataset_version == VERSION and candidate.id == "C02"
    artifacts = dict(DEMO_ARTIFACT) if st.checkbox("Use synthetic project artifact", value=demo_data,
                                                   key=f"sample-{candidate.id}") else {}
    for upload in (st.file_uploader("Evidence files", type=["txt","md","rst","py","ipynb"], accept_multiple_files=True) or []):
        try:
            name = upload.name
            if name in artifacts:
                raise ValueError("Duplicate source name. Rename the file and upload it again.")
            artifacts[name] = read_artifact(name, upload.getvalue())
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            st.error(f"{upload.name} · {error}")
    snippet = st.text_area("Candidate-provided snippet")
    if snippet:
        artifacts["Provided snippet"] = snippet
    rows = evidence_graph(claims, artifacts, candidate.skills)
    nodes, edges = {}, []
    for i,row in enumerate(rows):
        nodes[f"c{i}"] = f'{row["claim"]}\n{row["status"]}'
        for hit in row["matches"]:
            reference = f'{hit["source"]}:{hit["line"]}'
            refs = list(nodes.values())
            node = list(nodes)[refs.index(reference)] if reference in refs else f"s{len(nodes)}"
            nodes[node] = reference
            edges.append(f"c{i} -> {node}")
        with st.expander(f'{row["claim"]} · {row["status"]}'):
            if not row["matches"]:
                st.write("No source snippet was retrieved for this claim.")
            for hit in row["matches"]:
                st.write(f'{hit["source"]}, line {hit["line"]} · {hit["kind"]}')
                st.code(hit["snippet"])
    if nodes:
        st.graphviz_chart("digraph evidence {rankdir=LR;" + ";".join(
            f"{node} [label={json.dumps(label,ensure_ascii=False)}]" for node,label in nodes.items()
        ) + ";" + ";".join(edges) + "}")
    st.caption("Statuses describe the submitted material. Human reviewers should verify attribution and context.")
    if st.button("Apply supported evidence to candidate ranking"):
        update_candidate(replace(candidate, evidence=tuple(row["claim"].casefold() for row in rows
                                                          if row["status"] == "Supported")))
        st.success("Evidence coverage updated. Return to the hiring scenario or recommendations to see the score.")
    st.button("Continue to Evaluation Lab", on_click=jump, args=(PAGES[4],))


def evaluation():
    st.caption("Default relevance judgments are provisional synthetic fixtures with no independent review.")
    labels = json.loads(LABELS.read_text()) if state.dataset_version == VERSION else None
    with st.expander("Import or export datasets"):
        json_download("Download candidates", json.loads(export_records(state.candidates)), "candidates.json")
        json_download("Download jobs", json.loads(export_records(state.jobs)), "jobs.json")
        candidate_file = st.file_uploader("Candidate records", type=["json","csv"])
        job_file = st.file_uploader("Job records", type=["json","csv"])
        if st.button("Load dataset"):
            try:
                if candidate_file is None or job_file is None:
                    raise ValueError("Supply both record files.")
                candidates = import_records(candidate_file.getvalue(), candidate_file.name.rsplit(".",1)[-1], Candidate)
                jobs = import_records(job_file.getvalue(), job_file.name.rsplit(".",1)[-1], Job)
                if not candidates or not jobs:
                    raise ValueError("Supply at least one candidate and one job.")
                state.candidates, state.jobs = candidates, jobs
                state.active_job, state.person = jobs[0], candidates[0].id
                state.dataset_version = "imported"
                state.pop("experiment", None)
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        if st.button("Restore synthetic dataset"):
            state.candidates, state.jobs = demo()
            state.active_job, state.person = state.jobs[0], "C02"
            state.dataset_version = VERSION
            state.pop("experiment", None)
            st.rerun()
    labels_file = st.file_uploader("Relevance judgments (JSON)", type=["json"])
    dataset = st.radio("Benchmark dataset", ["Workspace dataset", "Expanded synthetic benchmark"], horizontal=True)
    k = st.number_input("Rank cutoff K", 1, 30, 5)
    active = st.checkbox("Benchmark current hiring scenario only", disabled=dataset != "Workspace dataset")
    if st.button("Run benchmark", type="primary"):
        try:
            candidates, jobs, version = state.candidates, state.jobs, state.dataset_version
            source = "provisional synthetic"
            if dataset == "Expanded synthetic benchmark":
                candidates, jobs, labels = expanded()
                version = EXPANDED_VERSION
            elif active:
                jobs = [state.active_job]
            if labels_file:
                if labels_file.size > 2_000_000:
                    raise ValueError("Labels limit is 2 MB.")
                labels = json.loads(labels_file.getvalue().decode("utf-8-sig"))
                source = "uploaded judgments"
            if not isinstance(labels, dict):
                raise ValueError("Provide job → candidate → grade judgments as JSON.")
            if active and dataset == "Workspace dataset":
                labels = {job.id: labels[job.id] for job in jobs}
            with st.spinner("Running ranking experiments…"):
                result = evaluate(candidates, jobs, labels, k, version, judgment_source=source)
                result["onboarding"] = onboarding(candidates, jobs, state.weights, k)
                state.experiment = result
        except (ValueError, KeyError) as error:
            st.error(str(error))
    result = state.get("experiment")
    if result:
        st.caption(f'{result["version"]} · K={result["k"]} · {result["timestamp"]}')
        st.caption(f'{result["judgment_source"]} · {result["judged_pairs"]:,} judged pairs')
        if any(row["pipeline"] == "semantic" and row["status"] != "Measured"
               for row in result["summary"]):
            st.info("Local embeddings were unavailable in this run. Hybrid and proposed rankings used TF-IDF.")
        table(result["summary"])
        measured = pd.DataFrame([row for row in result["summary"] if row["status"] == "Measured"]).set_index("pipeline")
        for title, columns in (
            ("Technical relevance", ["precision", "recall", "ndcg"]),
            ("Eligible candidate relevance", ["eligible_precision", "eligible_recall", "eligible_ndcg"]),
        ):
            if set(columns) <= set(measured):
                st.subheader(title)
                st.bar_chart(measured[columns])
        st.bar_chart(measured[["mean_ms","p95_ms"]])
        if result["results"]:
            failed = st.checkbox("Show only conflicts or unjudged recommendations")
            table([row for row in result["results"] if not failed or row["failures"] or row["grade"] in (None, 0)])
        st.subheader('Onboarding ablation')
        st.caption('Both policies stop when the same confidence rule fires. Agreement is measured against the full known-preference ranking afterward.')
        table(result['onboarding']['summary'])
        json_download('Download experiment', result, 'benchmark.json')


st.sidebar.markdown("## ◈ BeyondMatch")
st.sidebar.caption("INTELLIGENT RECRUITMENT LAB")
page = st.sidebar.radio("Workspace", PAGES, key="page")
st.sidebar.divider()
st.sidebar.caption("Independent prototype by Arti Mhaske for discussion with Elip. This is not an official Elip product.")
st.sidebar.caption("Local embedding model loaded" if local_model() else "TF-IDF mode · local embeddings unavailable")
st.title(page)
routes = dict(zip(PAGES[:5], (overview, reversal, opportunity, evidence, evaluation)))
if page in routes:
    routes[page]()
else:
    business_panel(page)


