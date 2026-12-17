"use strict";

const select = (id) => document.getElementById(id);
const inputs = select("candidate-inputs");
const statusLine = select("rank-status");
const results = select("results");
let profileNumber = 0;
let revision = 0;

function invalidateComparison() {
  revision++;
  results.replaceChildren();
  statusLine.textContent = "";
}

function node(tag, text, parent) {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  parent.append(element);
  return element;
}

async function json(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the required inputs.");
  return data;
}

function addProfile(profile = {}) {
  if (inputs.children.length >= 12) return;
  invalidateComparison();
  const card = node("fieldset", "", inputs);
  const legend = node("legend", profile.id || "Candidate " + (++profileNumber), card);
  const fileLabel = node("label", "Upload PDF or DOCX", card);
  const file = node("input", "", fileLabel);
  file.type = "file";
  file.accept = ".pdf,.docx";
  const textLabel = node("label", "Résumé text", card);
  const text = node("textarea", "", textLabel);
  text.value = profile.resume || "";
  text.required = true;
  text.rows = 4;
  text.maxLength = 32000;
  const extra = node("details", "", card);
  node("summary", "Qualification and EvidenceGraph", extra);
  const degree = node("input", "", node("label", "Reported qualification", extra));
  degree.maxLength = 100;
  degree.value = profile.qualification || "";
  node("p", "Paste a consented Python example without secrets. Static inspection links symbols to job skills. It cannot establish authorship or correctness.", extra);
  const code = node("textarea", "", node("label", "Python sample", extra));
  code.rows = 5;
  code.maxLength = 12000;
  code.value = profile.artifact || "";
  const remove = node("button", "Remove candidate", card);
  remove.type = "button";
  remove.className = "secondary";
  remove.onclick = () => { invalidateComparison(); card.remove(); if (!inputs.children.length) addProfile(); };
  card.profile = () => ({id: legend.textContent, resume: text.value, qualification: degree.value, artifact: code.value, extraction_token: card.token || ""});
  text.addEventListener("input", () => { card.token = ""; });
  file.addEventListener("change", async () => {
    if (!file.files.length) return;
    const body = new FormData();
    body.append("file", file.files[0]);
    text.disabled = true;
    select("compare").disabled = true;
    try {
      const extracted = await json("/api/extract", {method: "POST", body});
      invalidateComparison();
      text.value = extracted.text;
      card.token = extracted.token;
      statusLine.textContent = (extracted.warnings || []).join(" ") || "Review the extracted résumé before ranking.";
    } catch (error) {
      statusLine.textContent = error.message;
    } finally {
      text.disabled = false;
      select("compare").disabled = Boolean(inputs.querySelector("textarea:disabled"));
    }
  });
}

select("recruiter-form").oninput = invalidateComparison;
select("add-profile").onclick = () => addProfile();

select("load-demo").onclick = async () => {
  try {
    const data = await json("/api/recruiter/demo");
    select("qualification").value = data.qualification;
    select("alternative").value = data.alternative;
    select("equivalence").open = true;
    select("role").value = data.job;
    inputs.replaceChildren();
    data.candidates.forEach(addProfile);
    results.replaceChildren();
    statusLine.textContent = "Synthetic example loaded.";
  } catch (error) {
    statusLine.textContent = error.message;
  }
};

function render(report) {
  results.replaceChildren();
  const title = node("h2", "Candidate comparison", results);
  statusLine.textContent = "Ranking method · " + report.method;
  title.tabIndex = -1;
  const preview = node("details", "", results);
  node("summary", "Compare method order on these profiles", preview);
  const order = score => report.candidates.slice()
    .sort((a, b) => score(b) - score(a) || (a.id < b.id ? -1 : 1))
    .map(row => row.id).join(" → ");
  node("p", "TF-IDF · " + order(row => row.lexical), preview);
  const dense = report.candidates.every(row => row.semantic !== null);
  const retrieval = row => dense ? (row.lexical + row.semantic) / 2 : row.lexical;
  if (dense) {
    node("p", "Semantic · " + order(row => row.semantic), preview);
    node("p", "Hybrid · " + order(retrieval), preview);
  } else {
    node("p", "No embedding scores in this run. Evidence uses TF-IDF.", preview);
  }
  const weight = report.evidence_weight;
  node("p", "Evidence-aware · " + order(row => row.evidence === null ? retrieval(row) :
    (1 - weight) * retrieval(row) + weight * row.evidence), preview);
  report.candidates.forEach((candidate, index) => {
    const card = node("article", "", results);
    card.className = "panel";
    node("h3", `${index + 1}. ${candidate.id}`, card);
    node("p", `Rank score ${candidate.score.toFixed(3)} · TF-IDF ${candidate.lexical.toFixed(3)} · Evidence ${candidate.evidence?.toFixed(3) ?? "unavailable"}`, card);
    if (candidate.semantic !== null) node("p", "Embedding similarity " + candidate.semantic.toFixed(3), card);
    node("p", candidate.review_required.length
      ? `${candidate.review_required.length} required criteria to review`
      : "Review cited material before making a decision.", card);
    if (candidate.qualification) {
      node("p", "Qualification · original " + candidate.qualification.original +
        " → with alternative " + candidate.qualification.with_alternative, card);
    }
    if (candidate.graph.length) {
      const graph = node("details", "", card);
      node("summary", "EvidenceGraph · static code review", graph);
      node("p", "Code signals do not change résumé scores or clear mandatory checks.", graph);
      for (const link of candidate.graph) {
        node("h4", [candidate.id, link.requirement, link.claim, link.status].join(" → "), graph);
        node("p", "Résumé · " + link.resume_status + " " + link.sources.join(", "), graph);
        for (const hit of link.matches) {
          node("blockquote", hit.source + ":" + hit.line + " · " + hit.kind + " · " + hit.snippet, graph);
        }
      }
    }
    for (const requirement of candidate.requirements) {
      const detail = node("details", "", card);
      node("summary", `${requirement.text} · ${requirement.priority} · ${requirement.status}`, detail);
      node("p", requirement.reason, detail);
      for (const item of requirement.evidence) {
        const ref = Object.entries(item.reference).map(([key,value]) => key + " " + value).join(", ");
        node("blockquote", item.quote, detail);
        node("p", `${item.category} · ${item.id} · ${ref}`, detail);
      }
    }
  });
  title.focus();
}

select("recruiter-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  select("compare").disabled = true;
  statusLine.textContent = "Comparing candidates…";
  try {
    const version = revision;
    const report = await json("/api/recruiter/rank", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({job: select("role").value, method: select("method").value,
        qualification: select("qualification").value, alternative: select("alternative").value,
        evidence_weight: Number(select("weight").value),
        candidates: Array.from(inputs.children, card => card.profile())})
    });
    if (version === revision) render(report);
  } catch (error) {
    results.replaceChildren();
    statusLine.textContent = error.message;
  } finally {
    select("compare").disabled = false;
  }
});
addProfile();
