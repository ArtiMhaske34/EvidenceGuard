"""Supporting business and research pages."""
from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from core.economics import funnel, inference


def inputs(entries, prefix):
    cols = st.columns(3)
    return [cols[i%3].number_input(label, min_value=0., max_value=upper, value=float(default),
                                  key=f"{prefix}-{i}")
            for i,(label, default, upper) in enumerate(entries)]


def growth():
    st.caption("All inputs and outputs are hypothetical. Registration and employer introductions require voluntary opt-in "
               "and participation is independent of marketing consent.")
    scenario = st.selectbox("Starting assumptions", ["Conservative","Moderate","Optimistic"], index=1)
    index = ("Conservative","Moderate","Optimistic").index(scenario)
    args = inputs([
        ("Colleges", 5, None), ("Students reached per college", 300, None),
        ("Registration rate (%)", [8,15,25][index], 100.),
        ("Activation rate (%)", [40,55,65][index], 100.),
        ("Introduction rate (%)", [25,35,45][index], 100.),
        ("Hiring conversion (%)", [8,15,20][index], 100.),
        ("Available placements", 30, None), ("Annual base salary (₹)", 800000, None),
        ("Placement fee (%)", 8, 100.), ("Acquisition expenses (₹)", 20000, None),
        ("Servicing expenses (₹)", 35000, None), ("Refund rate (%)", 10, 100.)
    ], f"growth-{scenario}")
    for i in (2,3,4,5,8,11):
        args[i] /= 100
    result = funnel(*args)
    counts = ["Registrations","Activations","Introductions","Placements"]
    stages = ["Exposure", *counts]
    st.plotly_chart(px.funnel(x=[args[0]*args[1], *(result[key] for key in counts)], y=stages,
                             labels={"x":"Expected people","y":"Stage"}))
    st.dataframe(pd.DataFrame(result.items(), columns=["Measure","Hypothetical result"]), hide_index=True)


def economics():
    st.caption("Editable hypothetical prices in USD per million tokens. Monthly infrastructure applies to every route.")
    args = inputs([
        ("Candidates", 1000, None), ("Jobs", 30, None), ("Monthly matching requests", 2000, None),
        ("Input tokens per encode or review", 600, None), ("Output tokens per review", 100, None),
        ("LLM input price", 1, None), ("LLM output price", 3, None), ("Hosted embedding price", .1, None),
        ("Request cache hit rate (%)", 40, 100.), ("Retrieval shortlist size", 20, None),
        ("Monthly infrastructure (USD)", 30, None),
    ], "economics")
    args[8] /= 100
    data = pd.DataFrame(inference(*args))
    data["cache"] = data.cached.map({True:"Cached", False:"Uncached"})
    st.plotly_chart(px.bar(data, x="route", y="monthly", color="cache", barmode="group",
                           labels={"monthly":"Estimated USD per month","route":"Route"}))
    st.dataframe(data, hide_index=True)
    st.write("Shorter shortlists reduce reviews. Evaluate shortlist recall before treating the modeled savings as actionable.")
    if st.session_state.get("experiment"):
        st.subheader("Measured local ranking latency")
        measured = pd.DataFrame(st.session_state.experiment["summary"])
        st.dataframe(measured[["pipeline","mean_ms","p95_ms"]], hide_index=True)


def editable_table(label, key, rows):
    if key not in st.session_state:
        st.session_state[key] = pd.DataFrame(rows)
    imported = st.file_uploader(f"Restore {label} from JSON", type=["json"], key=f"{key}-file")
    if imported and st.button(f"Restore {label}", key=f"{key}-import"):
        try:
            records = json.loads(imported.getvalue().decode("utf-8-sig"))
            columns = st.session_state[key].columns
            if not isinstance(records, list) or not all(isinstance(row,dict) and not set(row)-set(columns)
                                                        for row in records):
                raise ValueError("Use the schema from an exported table.")
            st.session_state[key] = pd.DataFrame(records, columns=columns)
            st.session_state[f"{key}-revision"] = st.session_state.get(f"{key}-revision",0)+1
        except ValueError as error:
            st.error(str(error))
    st.subheader(label)
    edited = st.data_editor(st.session_state[key], hide_index=True, num_rows="dynamic",
                            key=f'{key}-editor-{st.session_state.get(f"{key}-revision",0)}')
    if st.button(f"Save {label} for this session", key=f"{key}-save"):
        st.session_state[key] = edited
        st.session_state[f"{key}-revision"] = st.session_state.get(f"{key}-revision", 0) + 1
        st.rerun()
    st.download_button(f"Export {label}", edited.to_json(orient="records", indent=2),
                       f"{key}.json", "application/json")


def competitors():
    names = ("LinkedIn","Wellfound","Simplify","Jobright","Teal","Jobscan","Huntr","LoopCV")
    fields = ("Target customers","User problems","Workflow","Features","Business model","Candidate pricing",
              "Employer pricing","Strengths","Limitations","Source URL","Verification date")
    editable_table("Research register", "competitors", [
        {"Platform": name, **dict.fromkeys(fields, ""), "Evidence status": "Research pending"} for name in names
    ])
    editable_table("Differentiation hypotheses", "differentiation", [{
        "Competitor feature": "Research pending", "Underlying need": "Understand why a qualified profile was excluded",
        "Alternative": "Employer-approved counterfactuals", "Expected value": "Find avoidable exclusions",
        "Implementation effort": "Medium",
    }])
    st.subheader("What we should deliberately not build")
    st.write("A generic application portal, a universal résumé score or unattended bulk applications.")


def journal():
    st.markdown((Path(__file__).parent/"docs"/"engineering_journal.md").read_text(encoding="utf-8"))


def roadmap():
    rows = []
    for name, category in (
        ("Hiring constraint experiments","Build now"),
        ("Evidence reviewer agreement","Validate through experiments"),
        ("Proactive employer discovery","Build later"),
        ("Reverse recruitment","Validate through experiments"),
        ("Agent-to-agent introductions","Build later"),
        ("Unattended hiring decisions","Do not build"),
    ):
        rows.append({"Feature": name, "Priority": category, "Problem evidence": "Research pending",
                     "Candidate value": "", "Employer value": "", "Business value": "",
                     "Technical feasibility": "", "Development effort": "", "Operating cost": "",
                     "Data requirements": "", "Risks": "", "Dependencies": "", "Success metrics": ""})
    editable_table("Prioritization workspace", "roadmap", rows)


def business_panel(page):
    routes = {"Growth Intelligence": growth, "AI Economics": economics, "Competitor Intelligence": competitors,
              "Engineering Journal": journal, "Strategic Roadmap": roadmap}
    routes[page]()
