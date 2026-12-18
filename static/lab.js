const $ = id => document.getElementById(id);
let report;
let matrixFilter;

function node(parent, tag, text = "", className = "") {
  const child = document.createElement(tag);
  child.textContent = text;
  child.className = className;
  parent.append(child);
  return child;
}

function matrix(parent, arm) {
  if (!arm.matrix) return;
  const panel = node(parent, "section", "", "panel matrix");
  node(panel, "h2", arm.name);
  const table = node(panel, "table");
  node(table, "caption", "Confusion matrix");
  const header = node(table, "tr");
  for (const label of ["Actual", "Predicted positive", "Predicted negative"]) {
    node(header, "th", label).scope = "col";
  }
  for (const [label, a, b] of [["Positive", "tp", "fn"], ["Negative", "fp", "tn"]]) {
    const row = node(table, "tr");
    node(row, "th", label).scope = "row";
    for (const key of [a, b]) {
      const button = node(node(row, "td"), "button", String(arm.matrix[key]), "secondary matrix-cell");
      button.type = "button";
      button.setAttribute("aria-label", `${arm.name} ${key.toUpperCase()} · ${arm.matrix[key]} cases`);
      button.onclick = () => {
        matrixFilter = {arm, key};
        $("case-filter").value = $("verdict-filter").value = "";
        $("matrix-selection").hidden = false;
        $("matrix-selection-label").textContent = arm.name + " · " + key.toUpperCase();
        filterCases();
        $("case-picker").focus();
      };
    }
  }
}

function latency(parent, arm, scale) {
  const box = node(parent, "div");
  node(box, "h3", arm.name);
  const buckets = [0, 0, 0, 0];
  for (const item of arm.cases) buckets[Math.min(3, Math.floor(item.latency_ms / scale))]++;
  buckets.forEach((count, index) => {
    const line = node(box, "div", "", "distribution");
    const end = index === 3 ? "+" : "–" + ((index + 1) * scale).toFixed(2);
    node(line, "span", (index * scale).toFixed(2) + end + " ms");
    const bar = node(line, "meter");
    bar.max = arm.cases.length;
    bar.value = count;
    bar.setAttribute("aria-label", line.firstChild.textContent);
    node(line, "span", String(count));
  });
  node(box, "p", `Median ${arm.latency_ms.toFixed(3)} ms · ${arm.tokens} provider tokens · $${arm.cost} provider cost.`);
}

function selected() {
  return report.experiments.find(experiment => experiment.id === $("experiment").value);
}

function renderCase() {
  const experiment = selected();
  const root = $("case-data");
  root.replaceChildren();
  const id = $("case-picker").value;
  if (!id) {
    node(root, "p", "No cases match this filter.");
    return;
  }
  const original = experiment.arms[0].cases.find(item => item.id === id);
  node(root, "h3", `${id} · ${original.category}`);
  node(root, "h4", "Source and reference");
  node(root, "pre", original.source);
  if (original.draft) node(root, "blockquote", original.draft);
  node(root, "p", "Expected · " + original.expected);
  const outputs = node(root, "div", "", "columns");
  for (const method of experiment.arms) {
    const item = method.cases.find(item => item.id === id);
    const panel = node(outputs, "article", "", "output");
    node(panel, "h4", method.name);
    node(panel, "pre", item.actual);
    node(panel, "p", item.reason);
    if (item.evidence.length) {
      const details = node(panel, "details");
      node(details, "summary", "Evidence and provenance");
      for (const quote of item.evidence) node(details, "blockquote", quote);
    }
  }
}

function filterCases() {
  const list = $("case-picker");
  const previous = list.value;
  list.replaceChildren();
  const term = $("case-filter").value.trim().toLowerCase();
  const verdict = $("verdict-filter").value;
  for (const item of selected().arms[0].cases) {
    const versions = selected().arms.map(method => method.cases.find(row => row.id === item.id));
    if (![item.id, item.category, item.source, item.draft].join(" ").toLowerCase().includes(term)) continue;
    if (verdict && !versions.some(row => row.actual === verdict || row.category === verdict)) continue;
    if (matrixFilter) {
      const row = matrixFilter.arm.cases.find(candidate => candidate.id === item.id);
      const positive = selected().id.startsWith("c-") ? value => ["CONTRADICTED", "INSUFFICIENT EVIDENCE"].includes(value) : value => value === "documented";
      const actual = positive(row.actual), expected = positive(row.expected);
      const key = expected ? actual ? "tp" : "fn" : actual ? "fp" : "tn";
      if (key !== matrixFilter.key) continue;
    }
    node(list, "option", `${item.id} · ${item.category}`).value = item.id;
  }
  if ([...list.options].some(option => option.value === previous)) list.value = previous;
  renderCase();
}

function renderExperiment() {
  const experiment = selected();
  matrixFilter = undefined;
  $("matrix-selection").hidden = true;
  const limits = {
    a: "Reading order and missing scans can hide facts. Compare the same rendered profile across formats. Real layouts remain unverified.",
    b: "A skill mention can resemble experience. Check false matches and missed evidence against synthetic support labels. Employer interpretation remains untested.",
    c: "Compare each rewrite to its original evidence. Deferring valid claims adds review effort. Independent ratings remain unavailable.",
    e: "Regression examples track earlier mistakes. Passing a known example cannot establish performance on unseen wording.",
    meta: "Meaning-preserving edits should retain the verdict. Small template changes do not cover open-ended language.",
    forms: "Inspect field-level predictions for unsafe fills. These tests use local forms and synthetic profiles. External websites remain untested.",
    routing: "This archived two-model protocol has no paired measurements. The V5 study tests a different routing design.",
    d: "Question counts cannot establish user satisfaction. Participant outcomes remain unmeasured."
  };
  $("description").textContent = experiment.description + " " + (limits[experiment.id.split("-")[0]] || "");
  for (const id of ["measures", "latency", "matrices"]) $(id).replaceChildren();
  const measured = experiment.arms.length > 0;
  $("latency-panel").hidden = $("explorer").hidden = !measured;
  $("evaluation-kind").textContent = measured
    ? `${experiment.arms[0].cases.length} synthetic cases · ${report.model} · ${report.input_version}`
    : experiment.id === "e" ? "Regression history" : "Measurements pending";
  if (!measured) return;
  for (const title of Object.keys(experiment.arms[0].metrics)) {
    const card = node($("measures"), "article", "", "panel measure");
    node(card, "h3", title);
    for (const [index, approach] of experiment.arms.entries()) {
      const score = approach.metrics[title];
      const value = score.value === null ? "Unavailable" : (score.value * 100).toFixed(1) + "%";
      node(card, "p", `${approach.name} · ${value} (${score.numerator}/${score.denominator})`);
      if (score.value !== null) {
        const bar = node(card, "meter", "", index ? "improved" : "");
        bar.max = Math.max(1, score.value);
        bar.value = score.value;
        bar.setAttribute("aria-label", approach.name + " " + title);
      }
    }
    const base = experiment.arms[0], alternative = experiment.arms.length > 1 ? experiment.arms.at(-1) : undefined;
    if (alternative && base.metrics[title].value !== null && alternative.metrics[title].value !== null) {
      const difference = (alternative.metrics[title].value - base.metrics[title].value) * 100;
      const lower = /error|unsafe|block|abstention|false eligibility/i.test(title);
      node(card, "p", `${difference > 0 ? "+" : ""}${difference.toFixed(1)} pp · ${lower ? "lower is better" : "higher is better"}`, difference === 0 ? "delta neutral" : (difference < 0) === lower ? "delta positive" : "delta negative");
    }
  }
  const slowest = Math.max(...experiment.arms.flatMap(method => method.cases.map(item => item.latency_ms)));
  const width = Math.max(.01, Math.ceil(slowest / .04) * .01);
  for (const method of experiment.arms) {
    latency($("latency"), method, width);
    matrix($("matrices"), method);
  }
  $("case-filter").value = "";
  $("verdict-filter").replaceChildren();
  node($("verdict-filter"), "option", "All results").value = "";
  const filters = new Set(experiment.arms.flatMap(method => method.cases.flatMap(row =>
    [row.category, row.actual.length <= 50 ? row.actual : ""].filter(Boolean))));
  for (const filter of [...filters].sort()) node($("verdict-filter"), "option", filter).value = filter;
  filterCases();
}

async function initialize() {
  try {
    const response = await fetch("/api/lab/results");
    if (!response.ok) throw Error();
    report = await response.json();
    if (!report.experiments.length) {
      $("lab-status").textContent = "No evaluation results yet. Run python research_lab.py to generate results.";
      return;
    }
    for (const experiment of report.experiments) {
      node($("experiment"), "option", experiment.name).value = experiment.id;
    }
    const measured = report.experiments.filter(experiment => experiment.arms.length).length;
    $("overview-copy").textContent = `${measured} measured experiment views · ${report.experiments.length - measured} pending. Compare baselines, inspect abstentions, and download the measured outputs.`;
    $("dataset-version").textContent = "Input version · " + report.input_version + " · " + report.model;
    $("experiment").value = "c-heldout";
    renderExperiment();
    $("lab-status").hidden = true;
    $("lab-workspace").hidden = $("export").hidden = false;
  } catch {
    $("lab-status").textContent = "The evaluation results could not be loaded.";
  }
}

$("experiment").onchange = renderExperiment;
$("case-filter").oninput = filterCases;
$("verdict-filter").onchange = filterCases;
$("clear-matrix").onclick = () => {
  matrixFilter = undefined;
  $("matrix-selection").hidden = true;
  filterCases();
};
$("case-picker").onchange = renderCase;
for (const control of document.querySelectorAll("[data-experiment]")) {
  control.onclick = event => {
    event.preventDefault();
    if (!report.experiments.some(experiment => experiment.id === control.dataset.experiment)) return;
    $("experiment").value = control.dataset.experiment;
    renderExperiment();
    if (control.dataset.case) {
      $("case-filter").value = control.dataset.case;
      filterCases();
      $("case-picker").focus();
    } else $("experiment").focus();
  };
}
initialize();


$("recruitment-lab").ontoggle = async function () {
  const panel = $("recruitment-data");
  if (!this.open || panel.hasChildNodes()) return;
  panel.textContent = "Reading published experiments…";
  try {
    const [catalog, ranking, workflow] = await Promise.all(["catalog", "onnx", "workflow"].map(async name => {
      const response = await fetch("/api/lab/recruitment/" + name);
      if (!response.ok) throw Error();
      return response.json();
    }));
    panel.replaceChildren();
    node(panel, "h3", "Integrated ranking · local MiniLM");
    for (const [name, result] of Object.entries(ranking.methods)) {
      const group = node(panel, "details");
      node(group, "summary", name + " · mean NDCG@3 " + result.mean_ndcg_at_3.toFixed(3));
      for (const item of result.cases) {
        node(group, "p", item.case + " · " + item.order.join(" → ") +
          " · grades " + item.order.map(id => item.grades[id]).join(", ") +
          " · NDCG@3 " + item.ndcg_at_3.toFixed(3));
      }
    }
    node(panel, "h3", "BeyondMatch · 300 profiles × 60 roles");
    for (const row of catalog.summary) {
      node(panel, "p", row.pipeline + " · technical NDCG@5 " + row.ndcg.toFixed(3) +
        " · eligible NDCG@5 " + row.eligible_ndcg.toFixed(3) + " · p95 " + row.p95_ms.toFixed(1) + " ms");
    }
    const picker = node(panel, "select");
    picker.setAttribute("aria-label", "Inspect a synthetic role");
    for (const job of new Set(catalog.results.map(row => row.job))) node(picker, "option", job);
    const cases = node(panel, "div");
    picker.onchange = () => {
      cases.replaceChildren();
      for (const row of catalog.results.filter(row => row.job === picker.value && row.position === 1)) {
        node(cases, "p", row.pipeline + " · first " + row.id + " · technical grade " + row.grade +
          " · eligible grade " + row.eligible_grade + " · constraints flagged " + (row.failures.join(", ") || "none"));
      }
    };
    picker.onchange();
    node(panel, "h3", "Historical onboarding replay");
    for (const row of catalog.onboarding.summary) {
      node(panel, "p", row.strategy + " · " + row.profiles + " profiles · mean questions " +
        row["mean questions"].toFixed(3) + " · exact top five " + (100 * row["exact top K"]).toFixed(1) + "%");
    }
    node(panel, "h3", "Candidate Studio · 60-role replay");
    node(panel, "p", workflow.note);
    for (const row of workflow.strategies) {
      node(panel, "p", row.strategy + " · " + row.cases + " scenarios · mean questions " +
        row.mean_questions.toFixed(3) + " · exact top three " + (100 * row.agreement).toFixed(1) + "%");
    }
  } catch {
    panel.textContent = "Could not read the recruitment reports. Check the JSON links above.";
  }
};
