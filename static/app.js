const el = id => document.getElementById(id);
let generation = 0;
let reviewGeneration = 0;
let extractionToken = "";
let confirmed = [];
let analysis;
let review;
let correction = "unreviewed";
const session = localStorage.evidenceguardSession ||= crypto.randomUUID();
const documents = {
  resume: {revision: 0, input: "file", message: "extraction", limit: ".pdf,.docx,.jpg,.jpeg,.png"},
  job: {revision: 0, input: "job-file", message: "job-extraction", limit: ".pdf,.docx,.txt"},
};

function setStage(name, available = Boolean(analysis)) {
  for (const link of document.querySelectorAll("[data-stage]")) {
    const stage = link.dataset.stage;
    const enabled = stage === "upload" || (available && (stage !== "clarify" || !el("questions").hidden));
    link.setAttribute("aria-disabled", String(!enabled));
    link.tabIndex = enabled ? 0 : -1;
    if (stage === name) link.setAttribute("aria-current", "step");
    else link.removeAttribute("aria-current");
  }
}

for (const link of document.querySelectorAll("[data-stage]")) {
  link.onclick = event => {
    if (link.getAttribute("aria-disabled") === "true") event.preventDefault();
    else setStage(link.dataset.stage);
  };
}

function add(parent, tag, text) {
  const child = document.createElement(tag);
  child.textContent = text;
  parent.append(child);
  return child;
}

async function api(path, body, method = "POST") {
  const options = {method};
  if (body instanceof FormData) options.body = body;
  else if (body !== undefined) {
    options.headers = {"Content-Type": "application/json"};
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw Error(typeof data.detail === "string" ? data.detail : "Check the input lengths and required fields.");
  return data;
}

function invalidateReview() {
  reviewGeneration++;
  review = undefined;
  correction = "unreviewed";
  for (const id of ["approve", "reject"]) el(id).disabled = true;
  el("verdict").replaceChildren();
  delete el("verdict").dataset.result;
  el("feedback").reset();
  el("feedback").hidden = true;
}

function invalidate() {
  generation++;
  analysis = undefined;
  el("results").hidden = true;
  el("status").textContent = "";
  resetOpportunities();
  el("opportunity-status").textContent = "";
  setStage("upload", false);
  invalidateReview();
}

function inputs() {
  return {resume: el("resume").value, job: el("job").value, confirmed, extraction_token: extractionToken};
}

const preferenceFields = ["mode", "location", "stage"];
const skipped = new Set();
let opportunityVersion = 0;

function resetOpportunities() {
  opportunityVersion++;
  skipped.clear();
  el("next-preference").replaceChildren();
  el("opportunity-results").replaceChildren();
  el("opportunity-status").textContent = "";
}

for (const id of ["catalog", "question-order", ...preferenceFields]) el(id).onchange = resetOpportunities;
el("find-opportunities").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const status = el("opportunity-status");
  const target = el("opportunity-results");
  const { resume, confirmed, extraction_token } = inputs();
  target.replaceChildren();
  if (!resume.trim()) {
    status.textContent = "Upload or paste a résumé first.";
    return;
  }
  button.disabled = true;
  const current = generation;
  status.textContent = "Comparing synthetic roles…";
  try {
    const version = ++opportunityVersion;
    const prefs = Object.fromEntries(preferenceFields.map(id => [id, el(id).value || null]));
    const next = el("next-preference");
    next.replaceChildren();
    const report = await api("/api/opportunities", { resume, confirmed, extraction_token,
      ...prefs, strategy: el("question-order").value, expanded: el("catalog").value === "expanded", skipped: [...skipped] });
    if (generation !== current || version !== opportunityVersion) return;
    const {field, options} = report.question;
    if (field) {
      add(next, "p", "Which " + ({mode:"work mode", location:"location", stage:"company stage"})[field] +
        " do you prefer? This could change your top three.");
      for (const value of [...options, "Skip"]) {
        const choice = add(next, "button", value);
        choice.className = "secondary";
        choice.type = "button";
        choice.onclick = () => {
          if (value === "Skip") skipped.add(field);
          else el(field).value = value;
          button.click();
        };
      }
    } else {
      add(next, "p", "No further questions suggested. You can still edit preferences above.");
    }
    for (const opportunity of report.opportunities) {
      const detail = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = opportunity.title + " · synthetic";
      detail.append(summary);
      add(detail, "p", [opportunity.mode, opportunity.location, opportunity.stage].join(" · "));
      if (opportunity.description) add(detail, "p", opportunity.description);
      add(detail, "p", "Score " + opportunity.score.toFixed(3) + " · Evidence " +
        (opportunity.evidence ?? 0).toFixed(3) + " · Preference " + opportunity.preference.toFixed(3) +
        " · Required items to review " + opportunity.review_required.length);
      for (const match of opportunity.requirements) {
        const line = document.createElement("p");
        line.textContent = match.text + " · " + match.status;
        detail.append(line);
        for (const source of match.evidence) {
          const quote = document.createElement("blockquote");
          const reference = Object.entries(source.reference).map(([key, value]) => key + " " + value).join(", ");
          quote.textContent = source.quote + " · " + source.category + " · " + reference;
          detail.append(quote);
        }
      }
      target.append(detail);
    }
    status.textContent = "Synthetic roles ranked with 75% evidence and 25% preference fit. Unknown preferences start at 0.5.";
  } catch (error) {
    if (generation === current) status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

for (const id of ["draft", "model"]) el(id).addEventListener("input", invalidateReview);

function clearDocument(kind, clearText = true) {
  const slot = documents[kind];
  slot.revision++;
  slot.pending = false;
  el(slot.input).value = "";
  el(slot.message).textContent = "";
  el(kind + "-file-summary").hidden = true;
  if (clearText) el(kind).value = "";
  if (kind === "resume") extractionToken = "";
}

async function uploadDocument(kind, file) {
  if (!file) return;
  const slot = documents[kind];
  const extension = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
  if (!slot.limit.split(",").includes(extension) || file.size > 4 * 1024 * 1024 || !file.size) {
    el("status").textContent = `Choose a nonempty ${slot.limit.replaceAll(".", "").toUpperCase().replaceAll(",", ", ")} file up to 4 MiB.`;
    return;
  }
  invalidate();
  const current = ++slot.revision;
  slot.pending = true;
  const body = new FormData();
  body.append("file", file);
  el("status").textContent = "Reading " + file.name + "…";
  try {
    const data = await api("/api/extract?kind=" + kind, body);
    if (current !== slot.revision) return;
    el(kind).value = data.text;
    if (kind === "resume") extractionToken = data.token;
    confirmed = [];
    el(slot.message).textContent = data.warnings.join(" ") || "Review the extracted text before analyzing.";
    el(kind + "-file-name").textContent = file.name + " · " + Math.max(1, Math.ceil(file.size / 1024)) + " KiB";
    el(kind + "-file-summary").hidden = false;
    el("status").textContent = "Document ready for review.";
  } catch (error) {
    if (slot.revision === current) el("status").textContent = error.message;
  } finally {
    if (slot.revision === current) slot.pending = false;
  }
}

for (const [kind, slot] of Object.entries(documents)) {
  el(slot.input).onchange = () => {
    const file = el(slot.input).files[0];
    el(slot.input).value = "";
    uploadDocument(kind, file);
  };
  const drop = el(kind + "-drop");
  drop.ondragover = event => { event.preventDefault(); drop.classList.add("dragging"); };
  drop.ondragleave = () => drop.classList.remove("dragging");
  drop.ondrop = event => {
    event.preventDefault();
    drop.classList.remove("dragging");
    if (event.dataTransfer.files.length !== 1) {
      el("status").textContent = "Drop one file in each upload area.";
      return;
    }
    uploadDocument(kind, event.dataTransfer.files[0]);
  };
  el(kind + "-view").onclick = () => {
    el(kind + "-preview").open = true;
    el(kind).focus();
  };
  el(kind + "-remove").onclick = () => {
    clearDocument(kind);
    confirmed = [];
    invalidate();
    el(slot.input).focus();
  };
  el(kind).oninput = () => {
    slot.revision++;
    slot.pending = false;
    if (kind === "resume") extractionToken = "";
    confirmed = [];
    el(slot.message).textContent = kind === "resume" ? "Edited text will use line references." : "";
    invalidate();
  };
}

el("sample").onclick = () => {
  invalidate();
  for (const kind of Object.keys(documents)) clearDocument(kind);
  confirmed = [];
  el("extraction").textContent = "";
  el("resume").value = "Education\nBEng, graduated 2026\nProjects\nBuilt a retrieval-augmented generation assistant using Python and FAISS.\nTechnical Skills\nPython, PostgreSQL";
  el("resume-preview").open = true;
  el("job-preview").open = true;
  el("job").value = "Required:\nPython\nPlaywright\nGraduated in 2026\nPreferred:\nRAG\nPostgreSQL";
};

el("clear").onclick = () => {
  el("inputs").reset();
  for (const id of ["catalog", "question-order", ...preferenceFields]) el(id).selectedIndex = 0;
  el("resume-preview").open = false;
  el("job-preview").open = false;
  for (const kind of Object.keys(documents)) clearDocument(kind);
  el("model").checked = false;
  extractionToken = "";
  confirmed = [];
  el("extraction").textContent = "";
  invalidate();
};

function cite(parent, source) {
  const ref = Object.entries(source.reference).filter(([key]) => key !== "bbox")
    .map(([key, value]) => key + " " + value).join(", ");
  add(parent, "blockquote", source.quote + " · " + source.section + " · " + ref);
}

function showWordingChanges(parent, original, draft) {
  const left = original.trim().split(/\s+/);
  const right = draft.trim().split(/\s+/);
  let start = 0, end = 0;
  while (start < Math.min(left.length, right.length) && left[start] === right[start]) start++;
  while (end < Math.min(left.length, right.length) - start &&
         left[left.length - 1 - end] === right[right.length - 1 - end]) end++;
  const removed = left.slice(start, left.length - end).join(" ");
  const added = right.slice(start, right.length - end).join(" ");
  if (!removed && !added) return;
  const details = add(parent, "details", "");
  add(details, "summary", "Compare changed wording");
  details.open = true;
  if (removed) add(add(details, "p", "Original wording: "), "del", removed);
  if (added) add(add(details, "p", "Proposed wording: "), "ins", added);
}

function renderMatches(id, matches) {
  const root = el(id);
  root.replaceChildren();
  if (!matches.length) add(root, "p", "No criteria of this type were extracted.");
  for (const item of matches) {
    const row = add(root, "article", "");
    add(row, "h3", item.text);
    add(row, "p", item.priority + " · " + item.status + " · " + item.reason);
    for (const evidence of item.evidence) cite(row, evidence);
  }
}

function renderQuestion() {
  const root = el("questions");
  root.replaceChildren();
  const question = analysis.matches.find(item => item.question &&
    !confirmed.some(fact => fact.example.startsWith(item.target + " — ")));
  root.hidden = !question || confirmed.length >= 12;
  if (root.hidden) return;
  add(root, "h2", "Clarify missing information");
  add(root, "p", question.question);
  const form = add(root, "form", "");
  const type = add(form, "select", "");
  type.setAttribute("aria-label", "Experience type");
  for (const [key, label] of Object.entries({
    project: "Used in a project", "academic-project": "Used in an academic project",
    "personal-project": "Used in a personal project", "industry-project": "Used in an industry project",
    employment: "Used in professional employment", internship: "Used in an internship",
    learning: "Currently learning", none: "No experience", unsure: "Unsure"
  })) add(type, "option", label).value = key;
  const example = add(form, "input", "");
  example.maxLength = 400;
  example.placeholder = "Describe what you did";
  example.setAttribute("aria-label", "Specific example");
  type.onchange = () => { example.hidden = ["none", "unsure", "learning"].includes(type.value); };
  add(form, "button", "Confirm and update");
  form.onsubmit = event => {
    event.preventDefault();
    if (!example.hidden && !example.value.trim()) {
      el("status").textContent = "Add a specific example before confirming.";
      example.focus();
      return;
    }
    const detail = example.hidden ? type.selectedOptions[0].textContent : example.value.trim();
    confirmed = [...confirmed, {category: type.value, example: question.target + " — " + detail}];
    runAnalysis();
  };
}

function selectSource() {
  invalidateReview();
  const source = analysis.evidence.find(item => item.id === el("source").value);
  const suggestion = analysis.suggestions.find(item => item.id === source?.id);
  el("original").textContent = source?.quote || "";
  el("draft").value = suggestion?.rewrite || source?.quote.trim() || "";
  const related = analysis.matches.filter(item => suggestion?.requirement_ids.includes(item.id));
  const instruction = suggestion?.issue || "Choose a source and edit the statement while preserving its facts.";
  el("issue").textContent = related.length ?
    instruction + " This source is relevant to " + related.map(item => item.text).join(", ") + "." : instruction;
  el("rewrite-brief").value = related.length
    ? "Emphasize " + related.map(item => item.text).join(", ") + " using only facts in this source."
    : "Clarify the action and outcome using only facts in this source.";
  el("verify").disabled = !source;
}

async function runAnalysis() {
  invalidate();
  const current = generation;
  el("status").textContent = "Finding evidence…";
  try {
    const data = await api("/api/analyze", inputs());
    if (current !== generation) return;
    analysis = data;
    el("next").textContent = data.next_action;
    el("progress-state").textContent = "Evidence reviewed for this application.";
    renderMatches("eligibility", data.eligibility);
    renderMatches("matches", data.matches.filter(item => !data.eligibility.some(criterion => criterion.id === item.id)));
    renderMatches("demonstrated", data.matches.filter(item => item.kind === "technical" && item.status === "documented"));
    renderQuestion();
    const groups = el("evidence-groups");
    groups.replaceChildren();
    for (const [label, statuses] of [
      ["Mentions and self-reported skills", ["mentioned"]], ["Learning or unsure", ["learning or unsure"]],
      ["Missing evidence", ["missing evidence"]], ["Conflicting evidence or confirmed gaps", ["conflicting evidence", "skill gap"]],
    ]) {
      const items = data.matches.filter(item => statuses.includes(item.status));
      if (!items.length) continue;
      const details = add(groups, "details", "");
      add(details, "summary", label + " · " + items.length);
      for (const item of items) {
        add(details, "p", item.text + " · " + item.reason);
        for (const evidence of item.evidence) cite(details, evidence);
      }
    }
    el("evidence").replaceChildren();
    el("source").replaceChildren();
    const sources = data.evidence.filter(item => !["contact", "none", "unsure"].includes(item.category));
    for (const item of data.evidence) cite(el("evidence"), item);
    for (const item of sources) add(el("source"), "option", item.category + " · " + item.quote.slice(0, 120)).value = item.id;
    if (data.suggestions.length) el("source").value = data.suggestions[0].id;
    selectSource();
    el("status").textContent = "Application analysis ready.";
    el("results").hidden = false;
    setStage("understand");
  } catch (error) {
    if (current === generation) el("status").textContent = error.message;
  }
}

el("inputs").onsubmit = event => {
  event.preventDefault();
  if (Object.values(documents).some(slot => slot.pending)) {
    el("status").textContent = "Wait for the document upload to finish.";
    return;
  }
  const missing = Object.keys(documents).find(kind => !el(kind).value.trim());
  if (missing) {
    el(missing + "-preview").open = true;
    el(missing).focus();
    el("status").textContent = missing === "resume" ? "Choose a document or paste resume text to continue." : "Add the job description to continue.";
    return;
  }
  runAnalysis();
};
el("source").onchange = selectSource;
el("reset-draft").onclick = selectSource;
el("verify").onclick = async () => {
  invalidateReview();
  setStage("verify");
  const current = reviewGeneration;
  const request = {...inputs(), draft: el("draft").value, source_id: el("source").value, allow_model: el("model").checked};
  el("verdict").textContent = "Checking the draft…";
  try {
    const result = await api("/api/verify", request);
    if (current !== reviewGeneration) return;
    review = {request, result};
    el("verdict").replaceChildren();
    el("verdict").dataset.result = result.verdict;
    add(el("verdict"), "h3", result.state);
    add(el("verdict"), "p", result.route + (result.mode === "model"
      ? " · " + result.model_version : " · Stayed on this device"));
    if (result.clarification) add(el("verdict"), "p", result.clarification);
    if (result.nli?.length) {
      const details = add(el("verdict"), "details", "");
      add(details, "summary", "Local meaning check · sentence and clauses");
      for (const row of result.nli) {
        add(details, "p", row.text + " — " + row.label);
        add(details, "small", Object.entries(row.scores).map(([key, value]) =>
          key + " " + Math.round(value * 100) + "%").join(" · "));
      }
      add(details, "p", "Model scores are estimates. They cannot authorize export.");
    }
    add(el("verdict"), "p", result.reason);
    showWordingChanges(el("verdict"), el("original").textContent, request.draft);
    const ordered = [...result.claims].sort((a, b) => Number(a.verdict === "SUPPORTED") - Number(b.verdict === "SUPPORTED"));
    for (const item of ordered) {
      const detail = add(el("verdict"), "details", "");
      detail.open = item.verdict !== "SUPPORTED";
      add(detail, "summary", item.verdict + " · " + item.risk);
      add(detail, "p", item.text + " — " + item.reason);
      if (item.quote) add(detail, "blockquote", item.evidence_id + " · " + item.quote);
      if (item.correction && item.verdict !== "SUPPORTED") add(detail, "p", "Source wording: " + item.correction);
    }
    if (!result.approval_token) {
      const actions = add(el("verdict"), "div", "");
      actions.className = "actions";
      function action(label, run) {
        const button = add(actions, "button", label);
        button.type = "button";
        button.className = "secondary";
        button.onclick = run;
      }
      action("Check another source", () => el("source").focus());
      action("Revise the claim", () => el("draft").focus());
      action("Use source wording", () => {
        el("draft").value = el("original").textContent;
        invalidateReview();
        el("draft").focus();
      });
      add(el("verdict"), "small", "Check your evidence and verify the edited draft again.");
    }
    el("approve").disabled = !result.approval_token;
    el("reject").disabled = false;
    el("feedback").hidden = false;
  } catch (error) {
    if (current === reviewGeneration) el("verdict").textContent = error.message;
  }
};

el("approve").onclick = async () => {
  const current = reviewGeneration;
  try {
    const data = await api("/api/approve", {review: review.request, token: review.result.approval_token});
    if (current !== reviewGeneration) return;
    correction = "approved";
    el("progress-state").textContent = "A verified rewrite was approved and exported.";
    el("approve").disabled = true;
    el("reject").disabled = true;
    const url = URL.createObjectURL(new Blob([data.text + "\n"], {type: "text/plain"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = "approved-resume-text.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 500);
    add(el("verdict"), "p", "Approved text exported.");
  } catch (error) {
    if (current === reviewGeneration) add(el("verdict"), "p", error.message);
  }
};

el("reject").onclick = () => {
  reviewGeneration++;
  correction = "rejected";
  el("reject").disabled = true;
  el("approve").disabled = true;
  add(el("verdict"), "p", "Rewrite rejected.");
};

el("feedback").onsubmit = async event => {
  event.preventDefault();
  const current = reviewGeneration;
  try {
    await api("/api/feedback", {
      session, suggestion: review.request.source_id, useful: el("rating").value === "yes",
      reason: el("reason").value, comment: el("comment").value, verdict: review.result.verdict,
      correction_status: correction, mode: review.result.mode, consent: el("consent").checked
    });
    if (current !== reviewGeneration) return;
    el("feedback").reset();
    el("feedback").hidden = true;
    add(el("verdict"), "p", "Feedback saved.");
  } catch (error) {
    if (current === reviewGeneration) add(el("verdict"), "p", error.message);
  }
};

el("delete").onclick = async () => {
  try {
    const result = await api("/api/feedback/" + session, undefined, "DELETE");
    el("status").textContent = "Deleted feedback records: " + result.deleted;
  } catch (error) {
    el("status").textContent = error.message;
  }
};
setStage("upload", false);
