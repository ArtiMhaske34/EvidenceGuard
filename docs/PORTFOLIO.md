# EvidenceGuard portfolio notes

**Short description.** A local recruitment research prototype that ranks résumé evidence against job criteria and shows the source behind each comparison.

**Recruiter summary.** A reviewer can compare what candidates list, learn or document through projects and work. The interface exposes unresolved requirements and supports human review.

**Measured work.** Existing fixed-draft regression testing found 13 to 5 misses and zero unsafe approvals across 22 unsupported drafts. The integrated four-case ONNX experiment measured .927 evidence-aware NDCG@3 and .567 hybrid NDCG@3 on author-labelled synthetic cases. See the [reliability benchmark](RELIABILITY_EVALUATION.md) and [integrated evaluation](../evaluation/unified-ranking-onnx.json).

**Stack.** Python, FastAPI, Pydantic, PDF and DOCX extraction, browser JavaScript, TF-IDF, optional MiniLM ONNX, optional Gemini and pytest.

- [Architecture](UNIFIED_ARCHITECTURE.md) and [portfolio diagram](evidenceguard-architecture.svg)
- [Candidate Studio screenshot](../screenshots/candidate-desktop.png)
- [Recruiter Studio screenshot](../screenshots/recruiter-studio.png)
- [EvidenceGraph and qualification example](../screenshots/evidencegraph.png)
- [Engineering Lab screenshot](../screenshots/engineering-lab-desktop.png)

## Two-minute demo

1. Load the Recruiter Studio example. Show the ranking by TF-IDF and then by evidence. Open the AWS citations.
2. Open Candidate Studio and show how a proposed change is checked against its original source.
3. Open the integrated evaluation from Engineering Lab. Explain the size of the synthetic study and what an independent reviewer would need to verify.

## Five-minute demo

Use the two-minute sequence. Add a DOCX upload, trace one displayed reference, change the evidence weight, and inspect a mandatory requirement that needs review. Walk through the optional semantic backend and the four-case ablation. Close with the known limits of evidence sources, small synthetic data, and provider reliability.

## Résumé wording

- Integrated source-linked résumé evidence with TF-IDF and optional MiniLM retrieval in a local FastAPI recruiter workflow.
- Evaluated the combined ranking on four controlled, author-labelled cases and documented score differences, source references and unresolved criteria.
