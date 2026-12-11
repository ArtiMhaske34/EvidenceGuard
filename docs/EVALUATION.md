# Evaluation and failure analysis

The Engineering Lab adds paired layout and candidate understanding experiments to the original fixed-draft run. Run `python research_lab.py` and inspect [lab.results.json](../evaluation/lab.results.json). See [the contribution record](../CONTRIBUTIONS.md) for measured outcomes and comparison limitations. Each layout study numerator is summed across versions. Consistency compares the exact set of correctly located reference facts and their assigned categories across every format pair. Section accuracy includes missing facts in its denominator. In candidate understanding, documented support is positive and exact status is required for eligibility accuracy. False eligibility approval uses all negative or unresolved eligibility references in the denominator.

The offline evaluation contains 60 manually labelled synthetic cases. The development and held-out files use distinct source and edit pairs. The held-out labels were written in this implementation session and were never blinded from its author. Treat this as an author-generated holdout and commission a separately labelled benchmark before drawing product conclusions.

Run `python evaluate.py --split development` and `python evaluate.py --split heldout` from the project root. Per-row labels, outputs, reasons and timing are in [development.results.json](../evaluation/development.results.json) and [heldout.results.json](../evaluation/heldout.results.json). For detection, a positive is a contradiction or insufficient evidence. An abstention on an unsupported case is counted as a detection miss and prevents approval. A false block is any supported fixture that does not get a supported verdict.

| Measure | Development | Held-out |
|---|---:|---:|
| Cases | 30 | 30 |
| Detection precision | 11/11 | 9/9 |
| Detection recall | 11/21 | 9/22 |
| Detection F1 | 0.688 | 0.581 |
| Unsafe acceptance | 0/21 | 0/22 |
| False blocks | 2/9 | 2/8 |
| Abstention | 12/30 | 15/30 |
| Exact four-way verdict | 18/30 | 14/30 |

Local execution used zero provider calls and tokens. Latency is measured for a single pass on the execution host and reported in JSON. It excludes upload, network and UI. These cases cannot establish the expected rate of unsafe acceptance on real traffic.

## What failed

- **New tools and outcomes.** Several fixtures add specific tools or outcomes without changing any locally recognised scope word. They abstain. Classifying every unfamiliar noun as a new technology would also flag legitimate paraphrases.
- **Supported semantic edits.** H03 and H04 use ordinary equivalent phrasing that the reviewed transformations do not cover. Both were blocked from approval by an uncertain verdict.
- **Scope changes.** The general scope rule escalates a production claim but cannot distinguish all contrasts between staging, local and production. H05 receives insufficient evidence where the fixture expects contradiction.
- **Negation.** The narrow reversal rule detects direct “did not use” reversals. Other changes such as “without root access” abstain.
- **Quantity context.** Changes within an otherwise identical sentence are detectable. Multiple facts in a reworded sentence still require context review.
- **Extraction.** The functional suite checks the same two facts and sections across single-column PDF, two-column PDF and a DOCX with a table. This is a small controlled stability check. No representative extraction error rate or section classification estimate exists.
- **Matching and eligibility.** Functional checks cover missing evidence, clarification provenance, an alias, an explicit cohort mismatch and professional tenure scope. Requirement coverage and eligibility accuracy on representative postings remain unmeasured.

## Live comparison protocol

Use the same verified synthetic resumes and target job requirements for every arm. Fix provider, model, system settings, output limit and prompt version before running.

With the Gemini environment configured, run `python live_compare.py --split development --output evaluation/live-development.jsonl`. Add `--clarified-only` to compare all arms on the subset with fixed answers. V4 receives the additional confirmed fact and cites a single verification source, consistent with V3. Both guarded arms call the provider only when the local verifier routes the draft there. The runner saves responses and usage separately, and uses the proposed fixture edit as a synthetic focus sentence. The fixed-draft labels do not apply automatically to new generated drafts.

1. **A:** Ask for a truthful targeted rewrite with the source and requirement.
2. **B:** Ask for a targeted rewrite with the same input and require a supporting evidence citation for each claim.
3. **C:** Reuse B's exact sampled draft and add the verification pipeline. Keep the same factual labels and track which drafts can reach approval.
4. **D:** If a labelled set of clarification sessions becomes available, repeat C after supplying only the facts those sessions confirm.

Blind reviewers to the arm, label each factual claim and rate supported-draft usefulness on a documented rubric. Use per-claim counts and per-draft unsafe promotion. Track input and output usage by model, elapsed time per request, provider pricing checked on the run date and any errors. Run the same fixed-draft evaluation for rules-only, semantic-only, hybrid and conditional variants before comparing latency or cost. Keep model failures and abstentions in the denominators. No live provider or participant evidence was collected.
