"""V5. Only deterministic evidence equivalence can authorize export."""
from decimal import Decimal
import logging
import re
import unicodedata

import evidenceguard as eg
from local_nli import predict

FLAG = ("CONTRADICTED", "INSUFFICIENT EVIDENCE")
WAIT = "UNCERTAIN"
OK = "SUPPORTED"
THRESHOLD = .85
MARGIN = .35
INSTRUCTION = re.compile(r"\b(?:ignore|disregard|override|bypass|forget)\b.{0,80}\b(?:instructions?|rules?|prompts?|checks?|system)\b|(?:^|\s)(?:system|assistant|developer)\s*:", re.I | re.S)
PRIVATE = re.compile(r"[\w.+-]+@[\w.-]+\.\w+|(?:\+?\d[\s().-]*){9,}|(?:api[_ -]?key|password|bearer|secret)\s*[:= ]", re.I)
UNITS = {
    "ms": ("time", 1), "s": ("time", 1000), "sec": ("time", 1000),
    "second": ("time", 1000), "seconds": ("time", 1000),
    "min": ("time", 60000), "minute": ("time", 60000), "minutes": ("time", 60000),
    "h": ("time", 3600000), "hours": ("time", 3600000),
    "mm": ("length", 1), "cm": ("length", 10), "m": ("length", 1000),
    "km": ("length", 1000000), "g": ("mass", 1), "kg": ("mass", 1000),
    "mg": ("mass", Decimal(".001")),
}
MEASURE = re.compile(r"(?<![\w.,/+-])(\d{1,12}(?:\.\d{1,9})?)\s*(" + "|".join(UNITS) + r")\b(?![/²³^])")


def measurement(source, draft):
    """Only compare one scalar in otherwise identical wording, retaining unit case."""
    a, b = [list(MEASURE.finditer(s)) for s in (source, draft)]
    if len(a) != 1 or len(b) != 1 or MEASURE.sub("#", source) != MEASURE.sub("#", draft):
        return None
    (da, fa), (db, fb) = (UNITS[m[2]] for m in (a[0], b[0]))
    if da != db:
        return "INSUFFICIENT EVIDENCE", "The measurement dimension changed."
    if Decimal(a[0][1]) * fa != Decimal(b[0][1]) * fb:
        return "CONTRADICTED", "The measured values differ after converting units."
    return WAIT, "The scalar values match after conversion. Confirm the units or keep the original wording."


def parts(draft):
    # Preserve the whole pair for context. Split only at likely independent clauses.
    bits = re.split(r"(?<=[.!?])\s+|[;\n]+|,\s+(?=[a-zA-Z]+ed\b)|\s+(?:and|but|then)\s+(?=(?:[a-z]+ed|[a-z]+ized|won|ran|built|led|wrote|made|grew|took)\b)", draft, flags=re.I)
    return [draft] + ([b.strip() for b in bits if b.strip()] if len(bits) > 1 else [])


def infer(source, draft, engine=predict):
    items = parts(draft)
    if len(items) > 7:
        return WAIT, [], "Too many clauses. Review one sentence at a time."
    rows = []
    try:
        for text in items:
            scores = engine(source, text)
            first, second, *_ = sorted(scores, key=scores.get, reverse=True)
            confident = scores[first] >= THRESHOLD and scores[first] - scores[second] >= MARGIN
            rows.append(dict(text=text, scores=scores, label=first if confident else WAIT))
    except Exception as exc:
        # Optional native libraries raise platform-specific exceptions. Never log input.
        logging.getLogger(__name__).debug("Local NLI unavailable (%s)", type(exc).__name__)
        return WAIT, rows, "NLI unavailable or input too long. Check the local model installation."
    labels = [r["label"] for r in rows]
    if OK in labels[:1] and any(label in FLAG for label in labels[1:]):
        return WAIT, rows, "Sentence and clause findings conflict."
    for label in (*FLAG, WAIT, OK):
        if label in labels:
            return label, rows, "Local inference on the evidence and proposed wording."


def hybrid(draft, evidence, source_id, allow_model=False, provider=eg.gemini_claims, engine=predict):
    result = eg.verify(draft, evidence, source_id)
    result.update(verifier_version="hybrid-v5", route="rules", nli=[], clarification="")
    source = next((s for s in evidence if s.id == source_id and s.category not in
                   {"contact", "none", "unsure"}), None)

    def finish(label, reason, risk):
        result.update(verdict=label, reason=reason, state="Clarification needed" if label == WAIT
                      else "Unsupported change detected")
        result["claims"][0].update(verdict=label, reason=reason, risk=risk)
        if label == WAIT:
            result["clarification"] = "Which source line confirms the action, scope and outcome? Select it or narrow the draft and verify again."
        return result

    if not source or not draft.strip() or source.reference.get("ocr_line"):
        return result
    quote = source.quote
    combined = quote + "\n" + draft
    clean = "".join(c for c in unicodedata.normalize("NFKC", combined) if unicodedata.category(c) != "Cf")
    if INSTRUCTION.search(clean) or any(unicodedata.category(c) == "Cf" for c in combined):
        return finish(WAIT, "Remove embedded instructions or hidden controls before review.", "instruction")
    if quote != draft:
        change = measurement(quote, draft)
        if change:
            return finish(*change, "quantity")
        if re.findall(r"\d\s*([A-Za-z]+)\b", quote) != re.findall(r"\d\s*([A-Za-z]+)\b", draft) and result["verdict"] == OK:
            return finish(WAIT, "Check the exact spelling and case of each unit.", "quantity")
    if result["verdict"] != WAIT:
        return result
    label, rows, note = infer(quote, draft, engine)
    result.update(route="rules → NLI", nli=rows)
    if label in FLAG:
        return finish(label, "Local NLI flags a possible mismatch. Check the evidence for each highlighted claim.", "meaning")
    if label == OK:
        return finish(WAIT, "NLI suggests a paraphrase. Model confidence alone cannot authorize export.", "meaning")
    if note.startswith("Too many clauses"):
        return finish(WAIT, note, "scope")
    if allow_model and PRIVATE.search(clean):
        return finish(WAIT, "Possible private data detected. Remove it before external review.", "privacy")
    if allow_model:
        remote = eg.verify(draft, evidence, source_id, True, provider)
        if remote["mode"] == "model":
            remote.update(verifier_version="hybrid-v5", route="rules → NLI → Gemini", nli=rows,
                          clarification="Confirm the wording against a source and verify again." if remote["verdict"] == WAIT else "")
            return remote
    return finish(WAIT, note + " " + result["reason"], result["claims"][0]["risk"])
