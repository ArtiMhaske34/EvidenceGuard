# EvidenceGuard contribution record

## Reference-led product upgrade

| Problem | Change and measured result | Limit |
|---|---|---|
| One résumé concealed layout diversity limits. | Three new profiles in twelve layouts raised baseline-to-improved recall from 12/36 to 27/36. | Unsupported scans account for nine misses. |
| A single-sentence matcher missed explicit continuation. | Added scoped adjacent-sentence evidence. Literal, alias-only and scoped support F1 were 4/7, 6/9 and 6/6 on new development cases. | The rule recognises a narrow set of explicit continuations. Embedding retrieval is unmeasured. |
| Wrapped labels included select option text. | Removed embedded controls from cloned labels and improved known fills from 4/5 to 5/5 on an independent development reproduction. | The original synthetic holdout stays frozen. |
| Reviewers could not drill down from a confusion count. | Matrix links, result filters and case navigation exposed all 13 held-out false negatives in Chrome. | Live and routing panels continue to show pending. |

This work uses independently implemented baselines. Public product descriptions establish scope and overlap. Rezifi's private system, its internal baselines and performance are outside this experiment.

## Reliability upgrade

| Contribution | Baseline and observed failure | Engineering change and measured result | Remaining limitation |
|---|---|---|---|
| Form intelligence | Literal labels missed reformulations and wrote project counts as professional tenure. | Contextual label matching and structured candidate facts reduced held-out unsafe fills from 2/31 to 0/31 and improved known-answer fills from 8/23 to 22/23. | Ten synthetic forms. One wrapped degree label included dropdown option text and was missed. |
| Metamorphic testing | Individual examples cover only one phrasing or layout at a time. | Paired tests verify output relationships. Held-out invariance was 7/7. Explicit meaning-change detection was 4/6. | Two unsupported changes abstained. The fixture families are authored and small. |
| Regression gate | Aggregate reporting can hide unsafe individual changes. | Frozen paired labels, digest checks and configurable thresholds passed on the current snapshot. An automated test injects a new unsafe decision and confirms the gate fails. | Thresholds guard the current offline fixture set. Live generation needs separately graded snapshots. |
| Five-arm live evaluation and routing | The previous live harness lacked a separate structured-only arm and model selection comparison. | Added the V3 structured-only and V5 clarified paths, a configurable two-model runner, bounded escalation and provider usage accounting. Timeout behaviour is verified in a synthetic test. | Live results, shared judge calibration, savings and independent labels remain pending. |

| Experiment | Before → problem → change | After and measured impact | Evidence and limitations |
|---|---|---|---|
| A · Resume interpretation | Plain PDF text interleaved two columns in A02. Plain DOCX paragraph traversal omitted the table in A04. Apply spacing-based PDF ordering and traverse DOCX tables. | Fact recall moved from 20/28 to 28/28. Section accuracy moved from 20/28 to 28/28. Cross-layout agreement moved from 11/21 to 21/21 variant pairs. | `documents.py`, `evaluation/stability.v1.json`, `tests/test_research_lab.py`. Seven renderings of one authored fact set, with shared heading classification across arms. |
| B · Candidate understanding | Literal matching read skill mentions as support and missed aliases and contextual eligibility. Contextual matching could also credit a skill paired with an unrelated verb on the same line. Group skills with their corresponding sentence and use source categories and explicit eligibility conditions. | Held-out support F1 moved from 2/7 to 6/6. Exact eligibility status moved from 0/3 to 3/3. A reproduced Docker false demonstration now returns “mentioned” and asks for evidence. | `evidenceguard.py`, `evaluation/understanding.v1.csv`, `tests/test_research_lab.py`. Twelve authored holdout cases, three with documented support. The comparator classifies text literally and has no section model. Results do not estimate production performance. |
| C · Factual optimisation | An exact text gate escalates every changed rewrite. Add local equivalence checks, scoped comparisons, cited verdicts and a live comparison harness. | Held-out false blocks moved from 6/8 to 2/8. The verifier explicitly flagged 9/22 unsupported edits, abstained on the remaining 13, and approved 0/22. The exact gate also approved 0/22. | `evaluate.py`, `research_lab.py`, `live_compare.py`, `evaluation/clarifications.v1.json`. Fixed drafts and offline rules. Live generation, adaptive comparison, human claim review and costs are pending. |
| D · Candidate review | A simultaneous form and raw warnings give little sense of the next decision. Add a guided upload, evidence-first results, clarification and side-by-side review with restoration. | The browser test exercised the flow through review and export. Human effort and satisfaction measurements remain pending. | `static/index.html`, `static/app.js`, `tests/browser_smoke.py`, `docs/USER_RESEARCH.md`. Pilot compares assisted and ordinary review with consenting participants. |
| E · Feedback-to-regression | A confirmed issue could still be a one-off review item. Add report disposition and make reproduced failures executable and visible. | The earlier failing decisions for project titles and same-line unrelated instructions now have two passing regression cases. | `server.py`, `static/developer.js`, `research_lab.py`, `tests/test_workflow.py`, `tests/test_research_lab.py`. Developers author anonymised regressions after investigating. Recurrence needs real feedback over time. |

## Acceptance criteria and evaluation

| Experiment | Hypothesis | Prototype acceptance |
|---|---|---|
| A | Layout-aware reading recovers facts missed by plain extraction. | Improve fact recall and label coverage on identical-content files. Report edit distance and expose source and order failures. |
| B | Source types and explicit eligibility rules afford distinctions that literal matching misses. | Keep the negative tenure guard, distinguish evidence gaps from skill gaps, and expose held-out decisions individually. |
| C | Local verification can clear safe edits while escalating unsafe or ambiguous ones. | Reduce false blocks relative to the exact gate without introducing an unsafe approval in the synthetic suite. Keep abstentions and unsupported detection separate. |
| D | Evidence-first review and specific clarification reduce candidate effort. | In the paired study, compare elapsed time and corrections, and inspect every unsafe approval before interpreting any effort reduction. |
| E | A confirmed problem can become a reproducible regression. | Preserve feedback disposition, reproduce a real development failure using synthetic text, and rerun the guard in CI. |

Research sources and limitations are in [RESEARCH.md](docs/RESEARCH.md). The app ships 91 synthetic scenarios across layout, understanding and fixed-draft evaluation, plus two overlapping regression examples. Reference labels are authored in this project and require independent review.
