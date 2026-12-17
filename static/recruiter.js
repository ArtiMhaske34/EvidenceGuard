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
  const fileLabel = node("label", "Upload PDF, DOCX or an image with local OCR", card);
  const file = node("input", "", fileLabel);
  file.type = "file";
  file.accept = ".pdf,.docx,.jpg,.jpeg,.png";
  const textLabel = node("label", "Résumé text", card);
  const text = node("textarea", "", textLabel);
  text.value = profile.resume || "";
  text.required = true;
  text.rows = 4;
  text.maxLength = 32000;
  const extra = node("details", "", card);
  node("summary", "Conditions, clarification and EvidenceGraph", extra);
  const years = node("input", "", node("label", "Reported professional years", extra));
  const budget = node("input", "", node("label", "Candidate minimum pay", extra));
  for (const field of [years,budget]) {
    field.type = "number";
    field.min = 0;
    field.step = "any";
  }
  years.max = 100;
  const exclusions = node("input", "", node("label", "Explicitly excluded modes, cities or company stages (comma-separated)", extra));
  exclusions.maxLength = 500;
  const degree = node("input", "", node("label", "Reported qualification", extra));
  degree.maxLength = 100;
  degree.value = profile.qualification || "";
  node("p", "Paste a consented Python example without secrets. Static inspection links symbols to job skills. It cannot establish authorship or correctness.", extra);
  const code = node("textarea", "", node("label", "Python sample", extra));
  code.rows = 5;
  code.maxLength = 12000;
  code.value = profile.artifact || "";
  const files = node("input", "", node("label", "Attach up to three Python files", extra));
  files.type = "file";
  files.accept = ".py";
  files.multiple = true;
  const category = node("select", "", node("label", "Candidate clarification", extra));
  for (const label of ["No clarification", "project", "internship", "employment", "learning", "unsure", "none"]) {
    node("option", label, category);
  }
  const example = node("textarea", "", node("label", "Candidate’s own words, with consent", extra));
  example.rows = 2;
  example.maxLength = 600;
  const remove = node("button", "Remove candidate", card);
  remove.type = "button";
  remove.className = "secondary";
  remove.onclick = () => { invalidateComparison(); card.remove(); if (!inputs.children.length) addProfile(); };
  card.profile = async () => {
    const selected = Array.from(files.files);
    if (selected.length > 3 || selected.some(f => !/\.py$/i.test(f.name) || f.size > 12000)) {
      throw Error("Choose up to three .py files of at most 12 KB each.");
    }
    const confirmed = category.selectedIndex ? [{category: category.value, example: example.value}] : [];
    const conditions = {years: years.valueAsNumber, budget: budget.valueAsNumber, exclusions: exclusions.value};
    return {conditions, samples: await Promise.all(selected.map(f => f.text())), confirmed, id: legend.textContent, resume: text.value, qualification: degree.value, artifact: code.value, extraction_token: card.token || ""};
  };
  text.addEventListener("input", () => {
    card.token = "";
    category.selectedIndex = 0;
    example.value = "";
  });
  file.addEventListener("change", async () => {
    if (!file.files.length) return;
    const body = new FormData();
    body.append("file", file.files[0]);
    text.disabled = true;
    select("compare").disabled = true;
    try {
      const extracted = await json("/api/extract", {method: "POST", body});
      invalidateComparison();
      category.selectedIndex = 0;
      years.value = budget.value = exclusions.value = "";
      example.value = code.value = degree.value = files.value = "";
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
    select("recruiter-form").reset();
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
  if (report.context_used) statusLine.textContent += " · role description and project statements";
  if (report.prioritize) statusLine.textContent += " · explicit conflicts last";
  title.tabIndex = -1;
  const preview = node("details", "", results);
  node("summary", "Compare technical order before constraint review", preview);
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
    if (candidate.semantic !== null) node("p", "Semantic component " + candidate.semantic.toFixed(3), card);
    node("p", candidate.review_required.length
      ? `${candidate.review_required.length} required criteria to review`
      : "Review cited material before making a decision.", card);
    const {conflicts, unknown} = candidate.conditions;
    if (conflicts.length) node("p", "Reported conflict · " + conflicts.join(", "), card);
    if (unknown.length) node("p", "Condition to confirm · " + unknown.join(", "), card);
    if (candidate.context_factor < 1) {
      node("p", "Raw similarity " + candidate.raw_semantic.toFixed(3) +
        " × 0.25 because the profile explicitly reports no practical use. Confirm the scope with the candidate.", card);
    }
    if (candidate.clarify.length) {
      node("p", "Clarify before deciding · " + candidate.clarify.join(", ") +
        ". Missing documentation does not establish a lack of skill. Add the candidate’s own account above and compare again.", card);
    }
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
      if (requirement.question) node("p", requirement.question, detail);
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
        context: select("context").value, prioritize: select("prioritize").checked,
        role: {years: select("years").valueAsNumber, budget: select("budget").valueAsNumber,
               mode: select("work-mode").value, location: select("city").value, stage: select("company-stage").value},
        qualification: select("qualification").value, alternative: select("alternative").value,
        evidence_weight: Number(select("weight").value),
        candidates: await Promise.all(Array.from(inputs.children, card => card.profile()))})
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
