# EvidenceGuard at a glance

**Research question.** Can AI-assisted application review trace what the source supports, surface missing facts, and detect unsupported changes while preserving useful edits?

The **Candidate Workspace** lets users upload a résumé and job description, inspect extracted text, clarify evidence, and verify a source-bound rewrite. The **Engineering Lab** compares independent baselines, opens individual cases from confusion matrices, records investigated failures, and exports measured outputs.

| Experiment | Measured result |
|---|---|
| Diverse layouts | Fact recall moved from 12/36 to 27/36 across twelve layouts, including three unsupported scans. |
| Evidence context | Literal, alias-only and scoped F1 were 0.57, 0.67 and 1.00 on six authored development cases. |
| Fixed-draft holdout | False blocks fell from 6/8 to 2/8. Unsupported detection flagged 9/22 and abstained on the other 13. |
| Form label regression | Removing nested options from extracted labels improved correct fills from 4/5 to 5/5 on a separate profile. |

The stack uses Python, FastAPI, Pydantic, SQLite and browser JavaScript, with a tested Node client. The browser benchmark runs on isolated local forms. Live model arms, embeddings, independent label review and participant research remain pending. The project used AI-assisted coding.
