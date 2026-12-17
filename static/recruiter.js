"use strict";

const select = (id) => document.getElementById(id);
const inputs = select("candidate-inputs");
const statusLine = select("rank-status");
const results = select("results");
let profileNumber = 0;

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
  const remove = node("button", "Remove candidate", card);
  remove.type = "button";
  remove.className = "secondary";
  remove.onclick = () => { card.remove(); if (!inputs.children.length) addProfile(); };
  card.profile = () => ({id: legend.textContent, resume: text.value, extraction_token: card.token || ""});
  text.addEventListener("input", () => { card.token = ""; });
  file.addEventListener("change", async () => {
    if (!file.files.length) return;
    const body = new FormData();
    body.append("file", file.files[0]);
    text.disabled = true;
    select("compare").disabled = true;
    try {
      const extracted = await json("/api/extract", {method: "POST", body});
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

select("add-profile").onclick = () => addProfile();

select("load-demo").onclick = async () => {
  try {
    const data = await json("/api/recruiter/demo");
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
  report.candidates.forEach((candidate, index) => {
    const card = node("article", "", results);
    card.className = "panel";
    node("h3", `${index + 1}. ${candidate.id}`, card);
    node("p", `Rank score ${candidate.score.toFixed(3)} · TF-IDF ${candidate.lexical.toFixed(3)} · Evidence ${candidate.evidence?.toFixed(3) ?? "unavailable"}`, card);
    if (candidate.semantic !== null) node("p", "Embedding similarity " + candidate.semantic.toFixed(3), card);
    node("p", candidate.review_required.length
      ? `${candidate.review_required.length} required criteria to review`
      : "Review cited material before making a decision.", card);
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
    render(await json("/api/recruiter/rank", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({job: select("role").value, method: select("method").value,
        evidence_weight: Number(select("weight").value),
        candidates: Array.from(inputs.children, card => card.profile())})
    }));
  } catch (error) {
    results.replaceChildren();
    statusLine.textContent = error.message;
  } finally {
    select("compare").disabled = false;
  }
});
addProfile();
