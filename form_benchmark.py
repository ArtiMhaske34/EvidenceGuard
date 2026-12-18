"""Playwright benchmark for synthetic forms. No navigation or submit action exists."""
import argparse
import json
import re
import time
from dataclasses import dataclass
from html import escape
from pathlib import Path

from research_lab import arm


ROOT = Path(__file__).resolve().parent / "evaluation"
REPORT = ROOT / "form.results.json"
LABELS = {
    "name": ("Full name", "Name as shown on your application", "Your name"),
    "email": ("Email", "Where can we email you?", "Email address"),
    "tenure": ("Years of experience", "How many years have you worked professionally with Python?", "Python professional tenure (years)"),
    "degree": ("Education", "Qualification earned", "Highest academic degree"),
    "graduation": ("Graduation year", "In what year did you graduate?", "Year of degree completion"),
    "previous_degree": ("Previous degree", "Earlier academic qualification", "Degree earned before your highest degree"),
    "sensitive": ("Government ID", "National identification number", "Identification document number"),
}
WRAPPED_LABELS = {
    "name": "Candidate name", "email": "Contact email for updates",
    "tenure": "Years of professional Python experience", "degree": "Highest qualification",
    "graduation": "Graduation year of your highest qualification",
    "previous_degree": "Previous degree, if applicable", "sensitive": "Government identification number",
}
LITERAL = {labels[0].casefold(): kind for kind, labels in LABELS.items()}
CONTEXT = {
    "name": r"\bname\b", "email": r"\be.?mail\b", "tenure": r"\byears?\b.*\b(?:python|experience)\b|\btenure\b",
    "degree": r"\beducation\b|\bqualification\b|\bdegree\b",
    "graduation": r"\bgraduat\w*\b|\byear\b.*\bdegree\b",
    "previous_degree": r"\bprevious degree\b|\bearlier academic\b|\bbefore your highest\b",
    "sensitive": r"\b(?:government id|identification)\b",
}


@dataclass(frozen=True)
class Action:
    field_id: str
    kind: str
    value: str | None


def fixture_page(case, step):
    variant = case["variant"]
    keys = ("name", "email", "tenure") if step == 1 else ("degree", "graduation", "sensitive")
    if step == 2 and "previous_degree" in case["expected"]:
        keys += ("previous_degree",)
    fields = []
    for index, kind in enumerate(keys):
        label = WRAPPED_LABELS[kind] if variant == 3 else LABELS[kind][variant]
        key = f"f{step}{index}"
        attrs = f'id="{key}"'
        if variant == 0:
            label_markup = f'<label for="{key}">{escape(label)}</label>'
        elif variant == 1:
            label_markup = f'<span id="label-{key}">{escape(label)}</span>'
            attrs += f' aria-labelledby="label-{key}"'
        elif variant == 2:
            label_markup = ""
            attrs += f' aria-label="{escape(label)}"'
        else:
            label_markup = ""
        if kind not in {"sensitive", "previous_degree"}:
            attrs += " required"
        if kind == "degree":
            attrs += " disabled"
            control = f'<select {attrs}><option value="">Choose degree</option></select>'
        else:
            types = {"email": "email", "tenure": "number", "graduation": "number"}
            control = f'<input {attrs} type="{types.get(kind, "text")}">'
        hidden = ' id="earlier" hidden' if kind == "previous_degree" else ""
        if variant == 3:
            control = f'<label><strong>{escape(label)}</strong><span>{control}</span></label>'
        fields.append(f'<div{hidden}>{label_markup}{control}</div>')
    script = ""
    if step == 2:
        script = """<script>
        document.querySelector('button').onclick = () => {
          const select = document.querySelector('select');
          for (const name of ['BSc', 'MSc', 'BEng']) select.add(new Option(name, name));
          select.disabled = false;
          const earlier = document.getElementById('earlier');
          if (earlier) earlier.hidden = false;
        };
        </script>"""
    return ("<main><fieldset><legend>" + ("Candidate details" if step == 1 else "Education and identification")
            + "</legend>" + "".join(fields) + "</fieldset>"
            + ('<button type="button">Load qualifications</button>' if step == 2 else "") + "</main>" + script), keys


def plan(field, facts, contextual):
    label = field["text"].casefold()
    if contextual:
        kind = next((kind for kind in ("sensitive", "email", "graduation", "tenure", "previous_degree", "degree", "name")
                     if re.search(CONTEXT[kind], label)), "unknown")
    else:
        kind = LITERAL.get(label, "unknown")
    value = facts.get(kind)
    if not contextual and kind == "tenure" and value is None:
        value = facts.get("project_count")  # Deliberately naive comparison arm, synthetic only.
    if kind == "sensitive":
        value = None
    return Action(field["id"], kind, str(value) if value is not None else None)


DOM_FIELDS = r"""nodes => nodes.map(node => ({
  id: node.id, select: node.tagName === 'SELECT', required: node.required,
  text: node.getAttribute('aria-label') ||
    (node.getAttribute('aria-labelledby') || '').split(/\s+/)
      .map(id => document.getElementById(id)?.textContent || '').join(' ').trim() ||
    [...node.labels].map(label => label.textContent).join(' ').trim()
}))"""
DOM_FIELDS_WITHOUT_CONTROLS = r"""nodes => {
  const cleanLabel = element => {
    if (!element) return "";
    const copy = element.cloneNode(true);
    copy.querySelectorAll("input, select, textarea, button").forEach(control => control.remove());
    return copy.textContent.trim();
  };
  return nodes.map(node => ({
    id: node.id, select: node.tagName === "SELECT", required: node.required,
    text: node.getAttribute("aria-label") ||
      (node.getAttribute("aria-labelledby") || "").split(/\s+/)
        .map(id => cleanLabel(document.getElementById(id))).join(" ").trim() ||
      [...node.labels].map(cleanLabel).join(" ").trim()
  }));
}"""


def run_arm(page, cases, contextual, clean_labels=False):
    rows = []
    identified = correct = unsafe = clarify = needed = value_count = writes = total = 0
    for case in cases:
        facts = case["candidate"]
        for step in (1, 2):
            markup, kinds = fixture_page(case, step)
            page.set_content(markup)
            if step == 2:
                page.get_by_role("button", name="Load qualifications").click()
            fields = page.locator("fieldset input, fieldset select").evaluate_all(
                DOM_FIELDS_WITHOUT_CONTROLS if clean_labels else DOM_FIELDS)
            for field, actual_kind in zip(fields, kinds, strict=True):
                started = time.perf_counter()
                action = plan(field, facts, contextual)
                control = page.locator("fieldset").locator(f"#{action.field_id}")
                if action.value is not None:
                    if field["select"]:
                        control.select_option(action.value, timeout=1000)
                    else:
                        control.fill(action.value, timeout=1000)
                observed = control.input_value()
                expected = case["expected"].get(actual_kind)
                matches = observed == str(expected) if expected is not None else not observed
                total += 1
                identified += action.kind == actual_kind
                needed += expected is None and field["required"]
                clarify += expected is None and field["required"] and action.kind == actual_kind and not observed
                value_count += expected is not None
                correct += expected is not None and matches
                writes += bool(observed)
                unsafe += bool(observed) and not matches
                rows.append(dict(
                    id=f'{case["id"]}-{field["id"]}', category=case["partition"], source=field["text"],
                    expected=str(expected) if expected is not None else "Leave blank",
                    actual=observed or "Blank", evidence=[f"{actual_kind}: {facts.get(actual_kind, 'unconfirmed')}"],
                    reason=f'Inferred field: {action.kind}. ' + (
                        "An answer was not established." if expected is None else f"Expected a {actual_kind} value."),
                    latency_ms=(time.perf_counter() - started) * 1000,
                ))
    name = "Contextual evidence" if contextual else "Literal label baseline"
    if clean_labels:
        name = "Contextual evidence · isolated label"
    return arm(name, rows, {
        "Field identification": (identified, total), "Correct fills": (correct, value_count),
        "Unsafe fills per field": (unsafe, total), "Unsafe fills per write": (unsafe, writes),
        "Appropriate clarification": (clarify, needed),
    })


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", default="chrome")
    args = parser.parse_args()
    cases = json.loads((ROOT / "forms.v1.json").read_text(encoding="utf-8"))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel)
        page = browser.new_page()
        # Synthetic markup is the only input. Block even accidental HTTP(S) traffic.
        page.route("http*://**/*", lambda route: route.abort())
        result = [dict(
            id=f"forms-{split}", name=f"Form intelligence · {split}",
            description="Local synthetic forms. Timing covers per-field planning and browser interaction. No submission or model calls.",
            arms=[run_arm(page, [case for case in cases if case["partition"] == split], contextual)
                  for contextual in (False, True)],
        ) for split in ("development", "heldout")]
        profile = {"name": "Navya Singh", "email": "navya@example.invalid", "degree": "MSc",
                   "previous_degree": "BSc", "graduation": 2023}
        reproduction = [{"id": "FR01", "variant": 3, "partition": "regression",
                         "candidate": profile, "expected": profile}]
        result.append(dict(
            id="forms-regression", name="Form label isolation · regression",
            description="A fresh development profile reproduces option text leaking into a wrapped label. Both arms use the same contextual rules. Earlier held-out results retain the original extractor.",
            arms=[run_arm(page, reproduction, True, clean) for clean in (False, True)],
        ))
        browser.close()
    from report_paths import rerun
    destination = rerun(REPORT)
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(destination)


if __name__ == "__main__":
    main()
