# BeyondMatch local improvements · 13 December 2026

## Expanded data and review

The reproducible catalog contains **300 synthetic candidates, 60 jobs and 18,000 provisional technical judgments** across six technical domains. Cases include paraphrased experience, adjacent skills, keyword-heavy negatives, project-only experience, budget conflicts, missing information and hard dealbreakers. The original 30-profile guided scenario remains available.

The evaluator reports technical relevance separately from relevance among profiles without a known hard constraint failure. Candidates with missing compensation or a required graduation year appear in a separate pending-review measure. Positive-label query counts and actual top-K judgment coverage are exposed. Profiles with unknown checks require human review.

[Independent review instructions](independent_review.md) and a 960-pair blinded packet are included. Reviewers have yet to submit grades. The numbers below use provisional synthetic judgments based on authored cases. Templates and judgments share design assumptions, so results do not establish production quality.

## Semantic benchmark

The experiment used the official ONNX export of the [all-MiniLM-L6-v2 sentence encoder](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) at revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`, with attention-mask mean pooling and normalized 384-dimensional output. All seven pipelines ran on the same profiles at K=5.

| Pipeline | Technical NDCG@5 | Eligible NDCG@5 | Known eligibility violations |
|---|---:|---:|---:|
| Keyword | .137 | .029 | 83% |
| Semantic | .216 | .059 | 77% |
| Hybrid | .583 | .663 | 0% |
| Proposed | .753 | .833 | 0% |
| Proposed without eligibility | .601 | .259 | 68% |
| Proposed without preference weighting | .770 | .850 | 0% |
| Proposed without semantics | .752 | .832 | 0% |

Semantic-only improved technical NDCG over keyword-only while lowering technical precision from .420 to .280. Within the full proposed ranker, removing semantic retrieval changed eligible NDCG by only .001. Disabling preference weighting improved eligible NDCG while increasing the recorded preference mismatch rate from approximately 81% to 89%. About 70% of the proposed ranker's returns had at least one unresolved check. The evaluator measures latency by pipeline, including shared caches, so the first semantic run pays the corpus encoding cost. See [full results](../data/expanded/experiment.json).

## EvidenceGraph

Static inspection now resolves import aliases and checks whether a claim matches the called implementation symbol. Imports and constructor-only artifacts carry limited support. FastAPI support requires an implemented route with a return value, and obvious stubs are excluded. Quoted library names, misleading aliases, shadowed names, dead branches and unrelated calls cannot establish a supported claim in the tested cases. This remains conservative static analysis. It cannot prove coverage, authorship or that code runs successfully.

## Adaptive onboarding

The UI and the replay share a question policy. It simulates plausible answers, minimizes expected uncertainty about the ordered shortlist, and stops when at least 80% of modeled answers predict the same order. Both strategies use that stopping rule. The replay observes the actual returned ranking and compares it to a full-known-preference ranking afterward. The policy assumes uniform plausible answers and tests at most six job-catalog answers per missing field. It permits skipping fields and manual editing.

Of 120 held-out synthetic profiles, 91 had an eligible shortlist and usable preferences. Adaptive asked **2.37 questions** on average versus **2.43** for fixed order, a total of five fewer questions. Both recovered the same shortlist membership for every evaluated profile. Exact order matched on **89/91** adaptive and **90/91** fixed profiles. The paired bootstrap difference in questions was approximately **−0.055** per profile, with a descriptive synthetic interval of approximately **−0.099 to −0.011**. These related synthetic cases do not establish a benefit for real candidates.

## Reproduce on Windows

From the project directory, set up the virtual environment described in the [README](../README.md), then run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-onnx.txt
$modelDir = Join-Path $PWD ".models\minilm"
New-Item -ItemType Directory -Force (Join-Path $modelDir "onnx") | Out-Null
$modelBase = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/c9745ed1d9f207416be6d2e6f8de32d1f16199bf"
curl.exe -fL "$modelBase/tokenizer.json" -o (Join-Path $modelDir "tokenizer.json")
curl.exe -fL "$modelBase/onnx/model.onnx" -o (Join-Path $modelDir "onnx\model.onnx")
$env:BEYONDMATCH_MODEL = $modelDir
$env:BEYONDMATCH_BACKEND = "onnx"
.\.venv\Scripts\python.exe -m core.run_benchmark --out local-run --require-semantic
```

Keep those environment variables set to use the same backend with `streamlit run app.py`. The ZIP contains the source, data and results. The model files are downloaded separately.

## Verification

The full suite passed **21 tests**, including Streamlit smoke tests, blind-packet and sparse-judgment checks, adversarial evidence cases, and paired onboarding assertions. The original Python runtime encountered Windows native wheel compatibility issues. The measured benchmark used the working ONNX CPU path.

Deployment and video recording are deferred.
