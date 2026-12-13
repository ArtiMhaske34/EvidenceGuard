## v0.1 · 8 December 2026

**Observed problem.** Candidate relevance and hard hiring requirements need to be evaluated independently. The environment initially could not resolve the package registry within the sandbox.

**Hypothesis.** Isolating employer-approved constraints will expose which change, or combination of changes, admits a technically relevant candidate.

**Implemented.** TF-IDF retrieval, optional local embeddings, structured eligibility, combined scenarios and provisional evaluation. Dependencies for the Streamlit application were installed into a workspace-local directory after the original install failed.

**Executed results.** Five initial pytest tests passed. The counterfactual test showed that candidate C02 entered the pool only when the employer approved both their degree category and relevant project experience.

**Remaining limitation.** The local semantic model has not been exercised in this environment. Synthetic technical grades lack independent review.

**Next experiment.** Collect blinded reviewer grades and measure ranking agreement on distinct jobs and candidates.

## v0.2 · 8 December 2026, 16:24 IST

**Observed problem.** The installed pandas binary failed to load under Windows Application Control during the first two Streamlit smoke tests.

**Hypothesis and change.** A compatible set of dependency versions should let Streamlit run while keeping the same app interfaces. The workspace used pandas 2.2.3, NumPy 1.26.4 and PyArrow 21.0.0, and the requirements now pin those versions.

**Executed results.** Local server health returned `ok`. The full suite passed 11 tests, including a guided walk from Match Reversal through evaluation. The executed provisional benchmark is recorded in data/benchmark.json.

**Remaining limitation and next improvement.** The default run used TF-IDF. Run the semantic baseline with a local model and add independent relevance and evidence judgments.

## v0.3 · 13 December 2026

Expanded to 300 synthetic candidates and 60 jobs, added separate eligible NDCG and blind-review intake, measured every pipeline with the official MiniLM ONNX weights, and tested adversarial evidence and a shared onboarding policy. The full suite passed 21 tests. See the [local improvements report](local_improvements.md) for measured results and limitations.
