# EvidenceGuard validation and remaining risks

This report records the earlier baseline. See [the subsequent context and constraint review](CONTEXT_REVIEW.md) for rules v4, optional conflict ordering and standalone image support.

## Ranking and weight selection

[Raw catalog run](../evaluation/scale.json) · [Explicit project variant](../evaluation/scale-augmented.json) · [Runner](../evaluate_scale.py)

The 18,000 pairs are the Cartesian product of 300 synthetic profiles and 60 jobs. The second run varies the same profiles. It does not double the independent sample size. The scale runner uses EvidenceGuard requirements, classifications, evidence weights and retrieval text, plus BeyondMatch TF-IDF and local MiniLM. It batches embeddings and reuses skill findings. Only skills become ranking queries. Repeated skill sets mean that several job descriptions have identical queries. Job narratives and role-specific constraints deserve further evaluation.

The first four job families (200 profiles, 40 jobs) select among 28 combinations of evidence share and mention credit. We maximize technical NDCG@5, breaking ties by proximity to the original settings. Two other families (100 profiles, 20 jobs) are reserved from weight selection. We inspected results while debugging, so this split is exploratory. The pooled run includes development data. Scores average gain over tied positions including ties across the cutoff. IDs in the top-five lists illustrate one ordering of ties.

| Method | Reserved technical NDCG@5 | Reserved eligible NDCG@5 |
|---|---:|---:|
| TF-IDF | 0.300 | 0.136 |
| MiniLM | 0.150 | 0.061 |
| Hybrid | 0.150 | 0.061 |
| Evidence-aware, default and selected | 0.850 | 0.277 |

The provisional labels come from synthetic scenarios. Eligible grades become zero for recorded BeyondMatch constraint failures. Unknown conditions remain open. The integrated ranking never rejects a candidate. A technically relevant result may still require substantial eligibility review.

The unchanged descriptions and skills yield no documented tool-use matches. The original 0.65 evidence share and 0.25 mention credit tie for best development performance. A seeded variant adds practice-project sentences independently of grades to a subset of profiles with skills. These sentences are synthetic and never enter the real app. The labels remain unchanged. On this variant, 0.65/0.50 improves reserved technical NDCG@5 from 0.916 to 0.933 while eligible NDCG@5 falls from 0.333 to 0.327. The app retains its original settings. There is no single validated optimum.

Use Python 3.12 with the root requirements, `onnxruntime==1.20.1` and `tokenizers==0.22.1`. Follow the [MiniLM download and environment instructions](../beyondmatch/docs/local_improvements.md). From the repository root run `python evaluate_scale.py` and `python evaluate_scale.py --augmented`. The benchmark makes no remote calls. Tiny floating point differences can change near-ties.

### Independent review

Give two reviewers separate copies of [the ungraded packet](../evaluation/ranking-blind.csv) without rankings, scenario grades or this report. Use the [variant packet](../evaluation/ranking-blind-augmented.csv) separately. Each contains eight randomly sampled profiles per job. Save completed copies under ignored `review-private/` and use pseudonymous IDs. Never enter personal information. Grade technical relevance 0 for no support, 1 for adjacent or mention-only, 2 for partial practical evidence and 3 for strong directly relevant work. Supply reasons and flag uncertainty. Run `python review_rankings.py evaluation/ranking-blind.csv review-private/a.csv review-private/b.csv`. The tool reports agreement and disputes. Independent reviews have not been collected. Distinct IDs alone cannot establish reviewer independence.

## Uncertainty and writing style

The [initial replay](../evaluation/style-before.json) and the stress section in the final scale run vary six presentations across eight skills. One candidate competes with an identical control and a mention-only profile. The initial rank of one uses an ID tie-break. First-person normalization and explicit same-section continuations keep all eight first-person and all eight wrapped examples at their original position. Swapping the two contact labels also preserved rank. Passive phrasing still moved all eight to third. A passive sentence can obscure who did the work. Recruiters can ask for a clarification, record the candidate's own explanation and rerun the comparison. These tests do not establish demographic fairness.

EvidenceGraph accepts a pasted snippet plus three Python files and cites local line numbers. Code is inspected statically. Candidate clarifications remain self-attested. A consistent fabricated claim can pass source comparison. Check identity, credentials, employer references and authorship independently before relying on them.

## Verification and provider reliability

Run `python evaluate_reliability.py`. [Rules v3](../evaluation/reliability-v3.json) adds checks for substituted tools, training promoted to practice, frequency, unsupported quantities and embedded instructions. One narrow instrumentation paraphrase preserves both named components. The original 30 cases informed these rules. All 22 unsupported drafts were flagged and seven of eight supported drafts passed. On 12 additional authored challenges, six of eight unsupported claims were flagged and the other two were deferred. Three of four supported drafts passed. Zero unsafe approvals in these samples cannot guarantee future behavior. The separate development set still has six misses among 21 unsupported drafts.

The [live Gemini pilot](GEMINI_PILOT.md) remains three validated responses from ten attempts. `EVIDENCEGUARD_RETRIES` defaults to zero. Set it to 1 or 2 to retry HTTP 502/503/504 after bounded waits. Quota errors, timeouts and invalid data do not trigger automatic transport retries. The app routes unavailable semantic review to human review. Retry attempts can consume quota. The transport logs attempt and error type without source text or credentials. Provider tests use mocks. No new live comparison is claimed.

## Local controls

Use only synthetic or explicitly consented data on loopback with one worker.

- Set any of `EVIDENCEGUARD_CANDIDATE_PASSWORD`, `EVIDENCEGUARD_RECRUITER_PASSWORD` and `EVIDENCEGUARD_ADMIN_PASSWORD` in the server environment to enable HTTP Basic sign-in. The usernames are `candidate`, `recruiter` and `admin`. Unconfigured roles cannot sign in when enabled. The recruiter role adds comparisons and the admin role adds feedback review and aggregate counters at `/api/developer/metrics`. With no passwords the app retains single-user local access. Keep secrets out of version control. This is a local role gate with shared passwords, unsuitable for public hosting.
- `EVIDENCEGUARD_RETENTION_DAYS` accepts 1 to 3650 and purges older SQLite feedback on database access. Without it there is no automatic purge. Browser deletion remains available. Purging rows does not erase backups.
- `python evaluate_operations.py` runs a [four-worker in-process smoke test](../evaluation/load-local.json) and [preference replay](../evaluation/preference-stress.json). A warm run completed 100 three-profile lexical requests with p95 around 78 ms. This excludes network, large uploads, OCR and semantic inference. A public deployment would require per-user identity, tenant isolation, rate limits, TLS, managed storage, retention enforcement, monitoring, privacy review and representative load testing.

### Local OCR

Install `python -m pip install -r requirements-ocr.txt` and set `$env:EVIDENCEGUARD_OCR = "1"` before launching the server in PowerShell. RapidOCR runs locally. For the second backend install Node with npm and run these commands in the repository root.

```powershell
npm ci --ignore-scripts
New-Item -ItemType Directory -Force .ocr-data | Out-Null
curl.exe -fL https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata -o .ocr-data/eng.traineddata
$env:EVIDENCEGUARD_TESSDATA = (Resolve-Path .ocr-data).Path
python evaluate_ocr.py
```

The English data SHA-256 used was `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`. Unset `EVIDENCEGUARD_TESSDATA` to run the RapidOCR comparison. The evaluation script explicitly enables OCR in its second arm. Recognition runs only on PDF pages with no extractable text and supports at most five such pages per file. Mixed pages with selectable text and an embedded scan can still lose facts. Standalone résumé images are available in the subsequent version. Signed OCR references carry page and line. Editing text drops signed provenance, so review edits against the original. OCR-derived lines cannot directly authorize a rewrite.

[RapidOCR](../evaluation/scan-results.json) recovered 28/36 exact facts and [Tesseract](../evaluation/scan-tesseract.json) recovered 32/36 versus 27/36 without recognition. These are three synthetic profiles in four formats. Joined words and punctuation loss remain visible in the reports.

## Adaptive onboarding

The original 108 scenarios showed no savings. The extended test varies six cities, six organization categories and three modes across four résumés for 432 simulated scenarios. Adaptive ordering averaged 2.979 questions and 98.61% exact top-three agreement. Fixed ordering with the same stopping rule averaged 2.972 and 98.38%. Asking all three supplies the reference order. Adaptive ordering remains experimental. Neither replay measured human time.
