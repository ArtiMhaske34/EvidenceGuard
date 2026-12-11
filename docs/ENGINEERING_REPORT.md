# EvidenceGuard

Independent engineering study · December 2026

## Reliability in AI-assisted applications

A candidate needs to know what their résumé demonstrates, which job requirements warrant clarification and whether a proposed edit stays true to the record. A personal project can support a technical skill while leaving professional tenure unresolved. An absent skill can reflect incomplete evidence. Treating either case as a simple keyword problem creates misleading conclusions.

Rezifi publicly describes tailoring, skill-gap analysis, application automation and tracking. Its public engineering role also mentions evaluation work. EvidenceGuard studies a narrower problem through paired baselines, source-level outputs and a candidate review prototype. All baselines were implemented independently. No comparative claims are made about Rezifi's production performance.

### Design and research

Document-layout work motivates holding résumé content fixed while changing its presentation. Natural language inference distinguishes support, contradiction and neutral evidence. Selective prediction provides a way to discuss the trade-off between a decision and escalation. Human-AI interaction research motivates visible evidence, repair and candidate control.

The candidate workspace shows demonstrated experience, asks a short clarification question and allows the user to verify a rewrite against its source. The Engineering Lab exposes paired case outputs, metrics, failure categories and latency. Both reuse a small Python application with a browser frontend and optional local feedback storage.

The initial audit found an existing upload, verification and feedback flow worth preserving. A standalone developer view and raw result files gave reviewers no paired comparison. The revised project adds the lab, keeps the candidate demo focused on evidence, and avoids expanding into job discovery or tracking.

## What changed and what measured better

There are 91 synthetic scenarios across layout, candidate understanding and rewrite verification. The references are authored within this study. Development and held-out cases have different records, but the authors knew the project architecture when writing them. Independent review and more representative datasets are needed.

### A · Résumé interpretation

Plain extraction interleaved text in the two-column PDF and omitted a DOCX table. Spacing-based layout extraction and explicit table traversal produced the intended order on these variants. Fact recall and section accuracy both moved from 20 of 28 to 28 of 28. Cross-format agreement moved from 11 to 21 of 21 pairs. Normalized word errors fell from 32 of 140 to zero. This used seven formats of one résumé. OCR and novel layout families were outside the sample.

A second layout run rendered three more profiles as single-column PDFs, two-column PDFs, DOCX tables and image-only scans. Fact recall improved from 12 of 36 to 27 of 36. All nine remaining misses were in unsupported scans, which were reported with extraction warnings.

### B · Candidate understanding

Literal matching could credit an unverified keyword, miss an alias and ignore explicit eligibility context. Evidence categories, aliases and narrow rules improved support F1 from 2/7 to 6/6 on 12 held-out cases. Explicit eligibility status moved from 0 of 3 to 3 of 3. There were only three positive support labels. These findings give useful reproductions and a testable mechanism, with limited coverage of real postings.

Six development cases compared literal, alias-only and scoped matching. F1 was 0.57, 0.67 and 1.00 respectively. A narrow adjacent-sentence rule recognized “Built a compiler. It uses Rust.” while leaving an unrelated instruction as a mention.

### C · Rewrite verification

An exact-text gate blocks changed wording. Local equivalence and verification reduced held-out false blocks from 6 of 8 to 2 of 8. It explicitly flagged 9 of 22 unsupported drafts and abstained on the remaining 13. Neither arm approved an unsupported draft in this sample. The comparison tests fixed drafts. It does not estimate hallucination rates for generated text.

## Form intelligence and reliability gates

The Chrome benchmark evaluated 63 field instances in ten synthetic application forms. On 31 held-out fields, contextual mapping improved correct fills from 8 of 23 to 22 of 23 and reduced unsafe fills from 2 to zero. All three required unknowns were recognized and left blank. The remaining miss was a wrapped label whose extracted text included the dropdown option strings. This run used local markup and had no submit action.

On a separate regression profile, removing nested controls from cloned labels raised known-answer fills from four of five to five of five. The original held-out results remain frozen.

### Metamorphic tests and regression policy

The held-out metamorphic checks preserved the expected behaviour on 7 of 7 equivalent transformations and explicitly flagged 4 of 6 meaning changes. The missed changes were sent to review. A versioned quality gate compares identical inputs, rejects label drift and blocks newly unsafe decisions. The lab also includes the earlier Docker false demonstration, where a skill appeared after an unrelated action on the same résumé line.

### Live comparison and integration

The five-arm Gemini runner separates ordinary and grounded prompts, structured claim assessment, hybrid verification and clarification-assisted verification. A separate fixed-draft benchmark compares always-strong, always-light and adaptive routing. A missing provider configuration prevented live runs. These experiments report no measured model savings, judge accuracy or generated-draft improvements.

The candidate interface and updated lab passed the browser workflow. The handoff includes a small Node client for analysis and verification. Participant research and independent reviews of fixture labels are pending. The prototype was developed with AI-assisted coding. The documented commands let a reviewer reproduce each offline result and distinguish synthetic cases, browser execution and pending live studies.
