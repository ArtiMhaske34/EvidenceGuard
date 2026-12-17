# Unified EvidenceGuard architecture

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

The unified candidate sample-role catalog uses the same requirement findings. BeyondMatch's preference, adaptive onboarding, EvidenceGraph artifact ingestion and qualification-equivalence research remain in the companion application. The unified API has no equivalent qualification override. Candidate Studio and Recruiter Studio share API logic without sharing a candidate database.

The beta audit found three weaknesses worth tracking. Résumé section aliases and action rules can miss valid paraphrases or misread claims wrapped across lines. The evidence experiment uses four constructed scenarios and has no independent recruiter judgments. Soft preferences and qualification equivalence need their own explicit user inputs before they can be integrated into this ranking. Test each change against the preserved experiments and the recovery branch `recovery/pre-unified-evidenceguard`.
