(() => {
  const by = id => document.getElementById(id);
  function add(parent, tag, text = "", cls = "") {
    const el = document.createElement(tag);
    el.textContent = text;
    el.className = cls;
    parent.append(el);
    return el;
  }
  const path = key => "/api/lab/validation/" + key;
  async function read(name) {
    const response = await fetch(path(name));
    if (!response.ok) throw Error(name);
    return response.json();
  }
  function table(parent, labels, rows) {
    const el = add(add(parent, "div", "", "scrollbox"), "table");
    const head = add(add(el, "thead"), "tr");
    labels.forEach(text => add(head, "th", text).scope = "col");
    const body = add(el, "tbody");
    rows.forEach(row => {
      const tr = add(body, "tr");
      row.forEach((value, i) => add(tr, i ? "td" : "th", value));
    });
  }
  function bar(parent, name, count, total) {
    const row = add(parent, "div", "", "plot");
    add(row, "span", name);
    const meter = add(row, "progress");
    meter.max = total || 1;
    meter.value = count;
    meter.setAttribute("aria-label", name);
    add(row, "strong", count + "/" + total);
  }
  function options(id, pairs) {
    by(id).replaceChildren();
    for (const [value, title] of pairs) add(by(id), "option", title).value = value;
  }
  const titles = {
    frozen: "Frozen · 30 new drafts", regression: "Regression · 30 drafts",
    stress: "Stress · 72 variants", development: "Development · 30 drafts"
  };
  const releases = [
    ["V1", "heldout.baseline.v1", "Wording checks", "Normalized wording and aliases catch direct matches. Meaning changes often went unflagged."],
    ["V2", "heldout.results", "Factual changes", "Added targeted checks for quantities, scope and polarity. Changes outside those patterns still need review."],
    ["V3", "reliability-v3", "Context and attribution", "Separated training from practice and checked tools and instructions. Previously seen examples influenced these rules."],
    ["V4", "verifier-stress-4", "Ownership and tools", "Checked responsibility, instrumentation and expanded scope. Repeated templates limit transfer to unfamiliar wording."],
    ["V5", "v5", "Local inference and guarded routing", "MiniLM NLI compares clauses. Optional Gemini reviews unresolved wording. Scores cannot unlock approval. Valid paraphrases can still be blocked."]
  ];
  const supported = "SUPPORTED";
  const flagged = verdict => ["CONTRADICTED","INSUFFICIENT EVIDENCE"].includes(verdict);
  function counts(rows) {
    const n = test => rows.filter(test).length;
    const positives = n(r => flagged(r.expected));
    const tp = n(r => flagged(r.expected) && flagged(r.actual));
    return {tp, fn: positives - tp, positives, negatives: rows.length - positives,
      unsafe: n(r => flagged(r.expected) && r.actual === supported),
      false_block: n(r => r.expected === supported && r.actual !== supported)};
  }
  function metrics(parent, group) {
    const rows = Object.entries(group).map(([name, cases]) => {
      const c = counts(cases);
      return [name, cases.length, c.tp, c.fn, c.unsafe, c.false_block];
    });
    table(parent, ["Method", "Cases", "Detected", "Missed", "Unsafe", "False blocks"], rows);
  }
  function pct(rate) {
    return rate.value == null ? "—" : (rate.value * 100).toFixed(1) + "%";
  }
  function verification(report) {
    const entries = Object.entries(report.frozen);
    const c = report.frozen.Hybrid.metrics.counts;
    by("headline").textContent = "Hybrid flagged " + c.tp + " of " + (c.tp + c.fn) +
      " unsupported claims. It also blocked " + c.false_block + " of " + (c.tn + c.fp) + " supported drafts.";
    const chart = by("snapshot");
    for (const [name, {metrics:m}] of entries) bar(chart, name, m.counts.tp, m.recall.denominator);
    const panel = by("five");
    metrics(panel, Object.fromEntries(entries.map(([k,v]) => [k,v.cases])));
    table(panel, ["Method","Precision","Recall","F1","Exact","Abstain"], entries.map(([k,{metrics:m}]) =>
      [k, ...[m.precision,m.recall,m.f1,m.exact_verdict,m.abstention].map(pct)]));
    table(panel, ["Method","Median ms","p95 ms","NLI pairs","API calls","Tokens"], entries.map(([k,{metrics:m}]) =>
      [k, m.median_ms.toFixed(2), m.p95_ms.toFixed(2), m.nli_pairs, m.network_calls, m.provider_tokens]));
    const usage = report.frozen.Gemini.metrics.outcomes;
    add(panel,"p", "Gemini 3.5 Flash-Lite · " + usage.validated + " validated, " + usage["503"] +
      " service errors and " + usage.TimeoutError + " timeouts. Local NLI startup and first pair took " +
      Math.round(report.cold_ms) + " ms.");
    add(panel,"p","Hybrid caught two more unsupported claims than rules + NLI, but called both contradictions instead of missing evidence. Exact accuracy did not improve.");
  }
  function diff(parent, row) {
    const panel = add(parent, "div", "", "paper");
    for (const [label, text, other, tag] of [["Evidence",row.source,row.draft,"del"],["Draft",row.draft,row.source,"mark"]]) {
      add(panel, "strong", label);
      const line = add(panel, "p");
      const tokens = other.toLowerCase().split(/\s+/);
      for (const token of text.split(/(\s+)/)) {
        if (!token.trim() || tokens.includes(token.toLowerCase())) line.append(token);
        else add(line,tag,token);
      }
    }
    add(panel, "strong", "Expected · " + row.expected);
    return panel;
  }
  function diagnosis(row) {
    if (row.outcome && !["validated","local"].includes(row.outcome))
      return ["No usable provider reply (" + row.outcome + ").","Review locally or retry later with consent."];
    if (row.actual === supported) return ["The match overstated what the source proves.","Ask for a direct citation for the changed action or responsibility."];
    if (row.expected === supported) return ["Valid wording did not clear the support check.","Check units, paraphrase and scope with the source author."];
    if (flagged(row.actual)) return ["The type of mismatch was misclassified.","Separate absent evidence from an explicitly incompatible fact."];
    return ["The verifier deferred an unsupported change.","Split the claim and request evidence for the new detail."];
  }
  function compare(parent, group, index) {
    const row = Object.values(group)[0][index];
    const panel = diff(parent, row);
    table(panel, ["Method", "Verdict", "Decision under this label"], Object.entries(group).map(([k,v]) =>
      [k, v[index].actual, v[index].actual === supported ? "Eligible for review" : "Blocked"]));
    add(panel, "small", "Experimental model-only verdicts simulate decisions. No export occurred.");
    return panel;
  }
  function explore(groups) {
    function showVersion(i) {
      const [name, file, title, copy] = releases[i];
      const panel = by("release");
      panel.replaceChildren();
      [...by("timeline").children].forEach((button,j) => button.setAttribute("aria-pressed", i === j));
      add(panel, "h3", name + " · " + title);
      add(panel, "p", copy);
      const c = counts(groups.regression[name]);
      add(panel, "p", "30 regression cases · " + c.tp + " detected · " + c.fn + " missed · " +
        c.unsafe + " unsafe · " + c.false_block + " false blocks");
      add(panel, "a", "Original report ↗").href = path(file);
    }
    releases.forEach(([name],i) => add(by("timeline"),"button",name).onclick = () => showVersion(i));
    showVersion(4);
    function history(reset) {
      const group = groups[by("cohort").value];
      const panel = by("history");
      panel.replaceChildren();
      const measure = by("measure").value;
      for (const [name, rows] of Object.entries(group)) {
        const c = counts(rows);
        bar(panel, name, c[measure], measure === "false_block" ? c.negatives : c.positives);
      }
      metrics(panel,group);
      const first = Object.values(group)[0];
      if (reset) options("compare-id", first.map((r,i) => [i, (r.id || "Case " + (i+1)) + " · " + r.draft]));
      by("difference").replaceChildren();
      compare(by("difference"), group, Number(by("compare-id").value));
    }
    by("cohort").onchange = () => history(true);
    by("measure").onchange = by("compare-id").onchange = () => history(false);
    history(true);
    options("fail-set", Object.entries(titles));
    function trace() {
      const group = groups[by("fail-set").value];
      const host = by("trace");
      host.replaceChildren();
      if (!by("failed").value) return add(host,"p","All verdicts matched on this selection.");
      const i = Number(by("failed").value);
      const r = group[by("fail-arm").value][i];
      const panel = compare(host, group, i);
      const [cause, next] = diagnosis(r);
      add(panel, "p", "Recorded finding · " + (r.reason || "No explanation saved."));
      add(panel, "p", "Likely cause · " + cause);
      add(panel, "p", "Possible improvement · " + next);
      add(panel, "button", "Try this pair below").onclick = () => {
        by("premise").value = r.source;
        by("hypothesis").value = r.draft;
        by("trial").replaceChildren();
        by("hypothesis").focus();
      };
    }
    function failures() {
      const rows = groups[by("fail-set").value][by("fail-arm").value];
      options("failed", rows.flatMap((r,i) => r.actual === r.expected ? [] :
        [[i, (r.id || "Case " + (i+1)) + " · " + r.draft]]));
      trace();
    }
    function dataset() {
      const keys = Object.keys(groups[by("fail-set").value]);
      options("fail-arm", keys.map(k => [k,k]));
      by("fail-arm").value = keys.at(-1);
      failures();
    }
    by("fail-set").onchange = dataset;
    by("fail-arm").onchange = failures;
    by("failed").onchange = trace;
    dataset();
  }
  async function lab() {
    const links = [...document.querySelectorAll(".rail a")];
    function select() {
      const active = links.find(a => a.hash === location.hash) ||
        (by(location.hash.slice(1))?.closest("#library") ? links.at(-1) : links[0]);
      for (const link of links) {
        by(link.hash.slice(1)).hidden = link !== active;
        if (link === active) link.setAttribute("aria-current","page");
        else link.removeAttribute("aria-current");
      }
      if (active.hash === "#ranking") by("recruitment-lab").open = true;
    }
    window.addEventListener("hashchange",select);
    document.querySelectorAll("[data-experiment]").forEach(b => b.addEventListener("click", () => {
      location.hash = "library";
      select();
    }, true));
    select();
    by("sandbox").onsubmit = async event => {
      event.preventDefault();
      const form = by("sandbox");
      const host = by("trial");
      form.querySelector("button").disabled = true;
      host.textContent = "Checking locally…";
      try {
        const response = await fetch("/api/verify", {method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({resume:"Projects\n" + by("premise").value, job:"Sandbox",
            draft:by("hypothesis").value,source_id:"E2",allow_model:false})});
        if (!response.ok) throw Error();
        const result = await response.json();
        host.replaceChildren();
        add(host,"h3",result.verdict + " · " + result.route);
        add(host,"p",result.reason + " " + result.clarification);
        for (const r of result.nli) add(host,"p",r.text + " — " + r.label);
      } catch { host.textContent = "Unable to verify. Check both lines and the local server."; }
      finally { form.querySelector("button").disabled = false; }
    };
    const files = [...releases.map(r => r[1]), "verifier-stress-3","image-ocr","ocr-v5","ranking-v5"];
    const [v1,v2,v3,v4,v5,stress,oldScan,scan,ranking] = await Promise.all(files.map(read));
    for (const key of [...files,"gemini-flash-lite","context-ranking","scan-tesseract","scale","preference-stress"])
      add(by("sources"),"a",key + ".json").href = path(key);
    const groups = {
      frozen: Object.fromEntries(Object.entries(v5.frozen).map(([k,v]) => [k,v.cases])),
      regression: {V1:v1.cases,V2:v2.cases,V3:v3.regression.cases,V4:v4.regression.cases,V5:v5.regression.cases},
      stress: {V3:stress.stress.cases,V4:v4.stress.cases,V5:v5.stress.cases},
      development: {V3:v3.development.cases,V4:v4.development.cases,V5:v5.development.cases}
    };
    const fingerprint = rows => JSON.stringify(rows.map(r => [r.source,r.draft,r.expected]));
    for (const group of Object.values(groups)) {
      if (new Set(Object.values(group).map(fingerprint)).size !== 1) throw Error("Inputs differ");
    }
    verification(v5);
    explore(groups);
    for (const [name,run] of [["Earlier",oldScan],["V5",scan]]) bar(by("scan-bars"),name,run.exact,run.checks);
    table(by("scan-bars"), ["Image","Earlier","V5"], scan.cases.map((r,i) =>
      [r.variant,oldScan.cases[i].exact,r.exact]));
    const rank = by("rank-note");
    add(rank,"h3","Can repetition inflate a keyword score?");
    add(rank,"p","We repeated SQL 12 times in profile A, then separately marked its skill lines as unconfirmed OCR. The two-profile test checks retrieval behavior only.");
    table(rank,["Input","A · TF-IDF","B · TF-IDF","Order"],ranking.map(r =>
      [r.variant,r.scores.A.toFixed(3),r.scores.B.toFixed(3),r.order.join(" → ")]));
    add(rank,"p","Repetition no longer changes the score in this example. A skills list still outranks a documented project in lexical mode.");
    by("research-status").hidden = true;
  }
  if (by("finding")) {
    read("v5").then(data => {
      const f = data.frozen;
      by("finding").textContent = "On 30 new synthetic drafts, the hybrid caught " +
        f.Hybrid.metrics.counts.tp + " of " + f.Hybrid.metrics.recall.denominator +
        " unsupported claims. Rules alone caught " + f.Rules.metrics.counts.tp +
        ". Both blocked " + f.Hybrid.metrics.counts.false_block + " valid drafts.";
    }).catch(() => {});
  } else lab().catch(() => {
    by("research-status").textContent = "Cannot compare these reports. Check that the saved datasets match and all files are present.";
  });
})();
