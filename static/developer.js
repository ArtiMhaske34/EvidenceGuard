const byId = id => document.getElementById(id);

function put(parent, tag, content) {
  const node = document.createElement(tag);
  node.textContent = content;
  parent.append(node);
  return node;
}

async function refresh() {
  try {
    const response = await fetch("/api/developer/feedback");
    if (!response.ok) throw Error("Could not load feedback.");
    const data = await response.json();
    byId("groups").replaceChildren();
    byId("reports").replaceChildren();
    if (!data.groups.length) put(byId("groups"), "li", "No negative feedback yet.");
    for (const group of data.groups) put(byId("groups"), "li", (group.reason || "No reason supplied") + " · " + group.count);
    for (const report of data.reports) {
      const row = put(byId("reports"), "article", "");
      put(row, "h3", "Report " + report.id + " · " + (report.reason || "No reason supplied"));
      put(row, "p", report.comment);
      put(row, "p", [report.suggestion, report.verdict, report.correction, report.prompt, report.model, report.timestamp].join(" · "));
      if (report.confirmed !== 0) {
        const state = put(row, "button", report.confirmed === 1 ? "Failure confirmed" : "Report dismissed");
        state.disabled = true;
        continue;
      }
      const actions = put(row, "div", "");
      actions.className = "actions";
      for (const [action, label] of [["confirm", "Confirm reproduced failure"], ["dismiss", "Dismiss report"]]) {
        const button = put(actions, "button", label);
        button.onclick = async () => {
          const buttons = [...actions.querySelectorAll("button")];
          buttons.forEach(control => { control.disabled = true; });
          try {
            const result = await fetch(`/api/developer/feedback/${report.id}/${action}`, {method: "POST"});
            if (!result.ok) throw Error("Could not update the report.");
            await refresh();
          } catch (error) {
            buttons.forEach(control => { control.disabled = false; });
            byId("status").textContent = error.message;
          }
        };
      }
    }
  } catch (error) {
    byId("status").textContent = error.message;
  }
}

refresh();
