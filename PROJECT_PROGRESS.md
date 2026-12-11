# Project progress

## Product and Lab polish

- Reproduced the previous 36 Python and two Node tests. The upgrade adds dual file uploads, previews and removal, staged navigation, grouped evidence and a visible before-and-after review.
- Added Lab navigation, measured percentage-point differences, matrix drill-down, verdict and category filters, and investigated failure links.
- Ran twelve diverse layout variants, six scope and alias development cases, and a separate wrapped-label Playwright regression. The upgrade passed 39 Python and two Node tests and Chrome smoke verification.
- Embeddings, live Gemini measurements, independent labels, shared deployment and real participant results remain pending.

## Final reliability upgrade

- Reproduced the previous 31-test suite and 91-scenario evaluation. The upgraded suite passes 36 Python tests, two Node client tests and the Chrome smoke workflow.
- Ran 63 synthetic form field instances and 26 metamorphic pairs. The held-out form arm mapped 30/31, filled 22/23 established answers and wrote 0/31 unsafe values. Held-out invariance passed 7/7 and explicit meaning changes passed 4/6.
- Versioned a fixed-draft baseline and ran the release gate. Added a failure-path test that introduces an unsafe approval. Added a Node client and documentation.
- Live Gemini runs and measured model cost remain blocked by missing provider configuration. Independent labels and participant sessions are pending. No external application traffic or recruitment occurred.

## Research-driven redirection

- Added the Career in Bloom candidate workspace and a separate Engineering Lab. Lab comparison, case search, evidence, confusion matrices, latency distributions and JSON export are fed by reproducible output.
- Ran 91 synthetic scenarios across three experiment families. The paired layout comparison recovered eight missing facts across seven rendered variants. The holdout verifier reduced false blocks from 6/8 to 2/8 versus the exact gate.
- Reproduced and corrected the Docker same-line false demonstration. The fix and the earlier project-title guard run as regressions. The feedback view can persist confirmed and dismissed reports.
- Implemented the V1–V4 live harness with versioned clarification answers. Live provider execution, grading, cost comparison, independent reference review, and participant measurements remain pending. Secondary hiring features were deferred.
- Updated the contribution records, source log, engineering report and demo. See [the revised audit](docs/REDIRECTION_AUDIT.md) and [CONTRIBUTIONS.md](CONTRIBUTIONS.md).
- Verified 31 Python tests and an isolated Chrome workflow. Inspected desktop and mobile candidate and Lab screenshots and all three rendered report pages.

## Completed and verified

- Audited the empty repository and converted ten unverified observations into explicit acceptance checks.
- Implemented editable PDF and DOCX extraction with source references, a classified evidence profile, requirement matching, limited eligibility checks, and candidate clarification.
- Added local rewrite checks, source citations, explicit approval, text export, feedback persistence, developer review and deletion. API integration tests cover approval binding, feedback persistence and document provenance.
- Ran 60 synthetic evaluation cases. The held-out split had 9 flagged of 22 unsupported, 2 blocked of 8 supported, 15 abstentions and 0 unsupported approvals. The per-case JSON contains the actual outcomes and timings.
- Ran 27 Python tests and a separate real Chrome smoke test. Chrome covered example analysis, clarification, approval and download, unsupported review, feedback saving and deletion, and invalidation. The screenshots came from that run.

## Decisions and limitations

- Windows Application Control blocked the PyMuPDF wheel. Layout extraction uses pypdf. Complex multi-column PDFs, rotated text, repeated page headings, image-only scans, and complicated tables still need explicit user review or another extractor. PDF positions are page and layout-line references. DOCX has block and table-cell references.
- Matching uses text and a small reviewed alias list. Multi-requirement sentences, skill word-sense disambiguation, robust extraction of dates and project titles, and open-ended eligibility need broader coverage. The UI presents evidence and guidance without a hiring-probability score.
- Local verification abstains on many real paraphrases and unfamiliar additions. The optional Gemini integration supplies experimental claim explanations and cannot issue approval. The provider has not been tested live with credentials.
- The feedback view is for a single trusted local machine. Report confirmation requires a developer to reproduce the issue and add a synthetic regression.
- The held-out split is synthetic and author-generated. Independent labels, live baseline comparisons, production-scale evaluation, and measurements of review effort remain open.

## Pending dependencies and participation

- Provide the original starter and plans if reproducing its reported failures is still important.
- Run the live semantic experiment with a configured Gemini model, an API key set privately, verified provider pricing and independently reviewed labels. Follow the documented comparison protocol.
- Recruit 5–8 consenting participants using the study kit. Collect review errors and timing before claiming that the interface saves time.
- Leave recruiter contact discovery, outreach and interview guidance pending until the core has stronger evidence. The current app recommends official application channels without doing external lookup.
