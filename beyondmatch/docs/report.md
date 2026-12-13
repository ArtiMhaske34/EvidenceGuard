# BeyondMatch development report

## Delivered

The repository contains ten Streamlit views. Match Reversal evaluates explicit salary, degree and project-experience alternatives, including combinations, candidate-level exclusions and a Pareto comparison. Opportunity DNA and EvidenceGraph share the active candidate and scenario. Evaluation Lab runs baseline and ablation experiments with importable judgments. Supporting pages provide two hypothetical cost models, a research register, a roadmap and a journal.

The code uses exact cosine search, explicit hard eligibility rules and a small weighted ranker. See [Architecture](architecture.md) for the code map and numerical examples. Project files include app.py, panels.py, the core/ modules, tests, the synthetic data and benchmark under data/, and the setup and explanation documents at the root and under docs/.

## Reproducible run

See the [Windows setup and five-minute demonstration](../README.md). The portable environment requires neither credentials nor paid API calls. The optional embedding path requires an on-disk model.

## Verification

The first core pass ran five tests. The full suite then passed 11 tests in 6.06 seconds, including the guided Streamlit flow and smoke tests across the supporting pages. The local Streamlit server returned `ok` from its health endpoint. The first UI run encountered a Windows Application Control error in the latest pandas binary. The tested setup pins pandas 2.2.3, NumPy 1.26.4 and PyArrow 21.0.0. The semantic model and an external deployment were outside this verification.

## Executed benchmark

Synthetic-1, 30 candidates, 30 jobs, K=5, provisional judgments, 8 December 2026. Latency is in milliseconds per job. Full results are in [benchmark.json](../data/benchmark.json).

| Pipeline | Precision | Recall | NDCG | Eligibility violations | Preference mismatches | Mean / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Keyword | .800 | 1.000 | .983 | 60% | 64% | .399 / .448 |
| Hybrid with TF-IDF fallback | .400 | .500 | .580 | 0% | 50% | .468 / 1.242 |
| Proposed with TF-IDF fallback | .400 | .500 | .580 | 0% | 50% | .360 / .506 |
| Without eligibility | .647 | .808 | .827 | 60% | 38% | .439 / .492 |
| Without preferences | .400 | .500 | .580 | 0% | 50% | .637 / 1.006 |
| Without semantics | .400 | .500 | .580 | 0% | 50% | .386 / .569 |

False exclusion was 0% across measured variants under the eligible-and-judged denominator. The semantic-only run was unavailable. The keyword baseline retrieved more technically relevant profiles while also surfacing hard conflicts. The test fixture showed no quality gain from the added preference weight. Adaptive and fixed replay both used 0.67 mean questions across 18 evaluable synthetic profiles. No paid inference occurred in this experiment.

## Remaining work

- Exercise the optional Sentence Transformers path on a host with the model installed. A semantic ablation requires this run.
- Collect independently reviewed technical and evidence judgments. The present explanation rubric is documented and the retrieval rules have automated checks. Reviewer agreement and explanation quality have no measured scores.
- The competitor register is seeded as research pending. Costs and business outcomes are hypothetical.
- Session data is transient. The evidence parser uses line-based chunks and static heuristics. It cannot establish authorship, deployment scale or production performance.
- Ranking does not measure protected-group fairness or real hiring outcomes. Review graduation-year and other filters against your organization's hiring policy before real-world use.
