# Unified EvidenceGuard architecture

## V5 verification path

The existing verification endpoint now calls hybrid.py. It retains the signed evidence and approval boundary, runs deterministic checks first, and uses local_nli.py for unresolved language. Remote review requires consent. The read-only research dashboard loads allowlisted snapshots. The sandbox calls local verification and never writes benchmark results. [Routing diagram, model contract and failure modes](V5.md#architecture)


## Recruiter review

The first impression should answer three questions. Can I try it quickly? Why did this candidate rank first? What could the system get wrong? Recruiter Studio opens with a synthetic example, selectable ranking methods and source references on every matched requirement. Open the case before interpreting the score.

## System overview

```mermaid
flowchart LR
  Candidate[Candidate Studio] --> API[Local FastAPI]
  Recruiter[Recruiter Studio] --> API
  API --> Extract[PDF and DOCX extraction]
  API --> Evidence[EvidenceGuard evidence rules]
  Evidence --> Rank[Evidence-aware ranking]
  Beyond[BeyondMatch TF-IDF and optional MiniLM] --> Rank
  API --> Lab[Engineering Lab]
```

## Technical boundaries

```mermaid
flowchart TD
  Browser[HTML CSS JavaScript] --> Server[server.py]
  Server --> Docs[documents.py]
  Server --> EG[evidenceguard.py]
  Server --> Bridge[recruitment.py]
  Bridge --> EG
  Bridge --> BM[beyondmatch core matching]
  BM --> ONNX[Optional local ONNX encoder]
  Server --> DB[SQLite for optional feedback]
```

## Source trace

```mermaid
flowchart LR
  Upload[Résumé upload] --> Text[Extracted text and signed references]
  Text --> Profile[Section-classified profile]
  Profile --> Match[Requirement matches]
  Match --> Score[Retrieval and evidence score]
  Score --> Review[Human review of source and open checks]
```

## Rewrite verification

```mermaid
flowchart LR
  Draft[Selected source and draft] --> Rules[Local verification]
  Rules -->|Supported| Token[Approval token]
  Rules -->|Needs review and candidate opts in| Gemini[Optional Gemini review for eligible drafts]
  Rules --> Review[Clarify or correct]
  Gemini --> Review
```

## Ranking and uncertainty

```mermaid
flowchart LR
  Q[Required and preferred technical criteria] --> L[TF-IDF]
  Q --> S[Optional normalized embeddings]
  Q --> E[Source-backed requirement findings]
  L --> R[Retrieval score]
  S --> R
  R --> C[Configurable evidence blend]
  E --> C
  E --> U[Unresolved mandatory criteria]
  C --> D[Ranked candidate cards]
  U --> D
```

TF-IDF uses BeyondMatch’s smoothed term weighting and cosine similarity. When a local model is available, hybrid retrieval averages TF-IDF and MiniLM cosine similarity. The evidence method blends retrieval and a weighted average of requirement findings. Documented work receives 1 and a mention receives 0.25. Learning, conflict and missing documentation receive zero contribution. Required and unspecified technical lines count twice as much as preferred lines. The default evidence share is 0.65 to prioritize explicit source support in the demo. This is a design setting, and the small controlled experiment did not independently validate it.

All candidates remain visible. Mandatory criteria without a documented status are marked for review. A project statement can document technical use. EvidenceGuard preserves its category and does not turn project work into professional tenure. Scores are ranking signals and have no probability interpretation. Structured demographic fields are absent, and retrieval excludes contact and education sections. Free text can still carry proxy information and has not been audited for fairness. This is local decision support for synthetic or consented data.

## Experiment paths

```mermaid
flowchart LR
  Cases[Synthetic fixed cases] --> Runner[evaluate_recruitment.py]
  Runner --> Base[TF-IDF semantic and hybrid]
  Runner --> Variant[Evidence-aware variant]
  Base --> Report[Per-case ranking and NDCG]
  Variant --> Report
  Tests[Upload verification and ranking integration tests] --> Gate[Pytest]
```

The four ranking cases are controlled examples with author-assigned grades. They test documentation context, required versus preferred criteria, and contradictory evidence. Run `python evaluate_recruitment.py` to reproduce the offline comparison. With the local model configured, route the output to a separate report before comparing with committed data.

## Preferences, code and qualifications

```mermaid
flowchart TD
  Sources[Résumé and clarifications] --> Findings[Requirement findings]
  Findings --> Fit[Weighted technical coverage]
  Fit --> Planner[Preference planner and recommendations]
  Catalog[Three examples or 60 synthetic roles] --> Planner
  Answers[Optional answers and skips] --> Planner
  Planner --> Studio[Candidate Studio]
  Findings --> Graph[EvidenceGraph by requirement ID]
  Snippet[Python sample and line numbers] --> Graph
  Graph --> Review[Recruiter review]
  Qualification[Original and alternative degree labels] --> Review
```

POST /api/opportunities projects each role onto its skills and three preference fields. Candidate Studio combines 75% technical evidence with 25% preference fit. Fit is the fraction of answered fields that agree, or 0.5 without answers. These are design weights. The full catalog contains additional eligibility conditions. This projection makes no eligibility claim and keeps every role visible.

The planner enumerates combinations of unanswered catalog values, assumes equal likelihood and prioritizes the question with least expected remaining uncertainty about the ordered top three. It stops when one ranking occurs in at least 80% of completions or there are no remaining questions. The screen shows actual scores given current answers. The planner's modal forecast can differ from that order. Skipped fields are excluded from subsequent questions.

POST /api/recruiter/rank accepts an optional reported qualification per person, plus required and alternative labels for one scenario. BeyondMatch checks exact case-insensitive matches. Missing inputs stay unknown. This scenario never overrides extracted requirements. The optional Python excerpt is capped at 12,000 characters. Static symbol checks connect job criteria to résumé source IDs and Python line numbers without executing the sample. A code signal cannot prove authorship, professional experience or correctness. Neither scenario labels nor snippets change the score or authorize a rewrite. Recruiter Studio also accepts three Python attachments. The standalone research app retains broader budget and experience scenarios. See [validation and local controls](VALIDATION.md) for OCR, review and access boundaries.

## Reproducibility and limitations

Run `python evaluate_workflow.py` for the [Candidate Studio replay](../evaluation/workflow.json). Four authored résumés each receive 27 answer combinations across 60 roles. Adaptive order, fixed order with the same stopping rule, and asking everything all used three questions and recovered the full-answer order every time. This shows no question savings. Timing covers uncached engine calls on one machine.

For the original benchmark, follow the [local MiniLM setup](../beyondmatch/docs/local_improvements.md) and run `python -m core.run_benchmark --out ../replay --require-semantic` from beyondmatch/. A fresh ONNX run matched the seven published technical NDCG@5 scores and historical onboarding summary. Semantic eligible NDCG@5 was 0.059549 versus the archived 0.059146. Some candidate orders differed, including BJ012. The cause has not been isolated. The Lab serves the unchanged [historical report](../beyondmatch/data/expanded/experiment.json).

Section parsing and paraphrase recognition can miss evidence. Independent recruiter judgments, participant testing and fairness validation are outstanding. The workspaces share logic without maintaining a candidate database.
