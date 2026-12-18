# EvidenceGuard · Evidence-Grounded Recruitment Intelligence System

EvidenceGuard is an independent research prototype for evidence-first application review and candidate comparison. It connects EvidenceGuard's source-linked résumé findings with BeyondMatch retrieval so a reviewer can distinguish a skill-list mention from documented work. The prototype has no affiliation with Rezifi or Elip.

## V5 · Hybrid verification

[Overview](http://127.0.0.1:8765/overview) · [System Evolution](http://127.0.0.1:8765/lab#evolution) · [Failure Explorer and sandbox](http://127.0.0.1:8765/lab#failures) · [Architecture, limitations and reproduction](docs/V5.md)

V5 adds CPU-based natural language inference (NLI) to the existing verifier. Rules check factual changes, local MiniLM compares the claim with its evidence, and optional Gemini review handles selected unresolved cases. Only deterministic support can enable a human to approve an export.

**30 new synthetic drafts, 20 unsupported and 10 supported.** Hybrid detection increased from 5/20 with the original rules to 17/20. Both approaches blocked six valid drafts. NLI alone matched more exact labels but accepted an unsupported leadership claim. The cases are author-generated and have no independent human validation.

| Method | Flagged | Missed | Unsafe | False blocks | Exact |
|---|---:|---:|---:|---:|---:|
| Rules | 5 | 15 | 0 | 6 | 9/30 |
| NLI | 16 | 4 | 1 | 2 | 21/30 |
| Gemini | 14 | 6 | 0 | 3 | 14/30 |
| Rules + NLI | 15 | 5 | 0 | 6 | 17/30 |
| Hybrid | 17 | 3 | 0 | 6 | 17/30 |

Gemini returned 21 validated replies, seven HTTP 503 responses and two timeouts. The hybrid replay used three of those attempts. Its two extra detections were misclassified as contradictions. On the older regression set V5 deferred an injection that V4 had flagged. [Case data and latency](evaluation/v5.json) · [Failure analysis](docs/V5.md#failure-analysis)

![Engineering Lab results](screenshots/lab-v5.png)

## Earlier validation

| Check | Measured result | Scope |
|---|---|---|
| [Constraint review](evaluation/context-ranking.json) | Eligible NDCG@5 rose from 0.277 to 0.880 with explicit conflict ordering and 0.909 with context and rules | Exploratory rerun of 20 synthetic jobs × 100 profiles. Evaluation and ordering use overlapping conditions. |
| [Raw semantic retrieval](evaluation/context-ranking.json) | 0.099 contextual vs 0.150 skill-only and 0.300 TF-IDF technical NDCG@5 | Raw embeddings still underperformed. The gains above rely on explicit rules. |
| [Scanned PDFs](evaluation/scan-tesseract.json) | 27 → 32 of 36 exact facts | Three synthetic résumés across four layouts each |
| [Rewrite verification](evaluation/verifier-stress-4.json) | Rules v4 flagged 8/8 earlier challenges and 48/48 unsupported template variations | Inspected regression cases. Three development misses remain. Six supported variations required review. |
| [Image OCR](evaluation/image-ocr.json) | 15/16 normalized lines | Four versions of one synthetic example |

[Earlier methods, classifier results and limitations](docs/CONTEXT_REVIEW.md) · [Recruiter view](screenshots/constraint-review.png)

The ranking experiment uses provisional scenario grades. A high technical score can coexist with poor eligibility alignment. [Methods, negative results and remaining risks](docs/VALIDATION.md) · [Validation screenshot](screenshots/validation.png) · [Historical verifier study](docs/RELIABILITY_EVALUATION.md)

**Earlier V4 Gemini comparison · 30 regression drafts.** Local rules and guarded review each flagged **22/22 unsupported drafts** with **zero unsafe approvals** and matched **28/30 exact labels**. Guarded review consulted Gemini on one case and left it for human review.

Gemini alone returned **19/30 validated verdicts**. It flagged all 13 unsupported drafts in those replies, but seven confused missing evidence with contradiction. Exact matches were **12/19** among validated replies and **12/30** overall. Ten requests returned HTTP 503 and one reply failed validation. These are developer-reviewed regression cases. [Full comparison](docs/GEMINI_FLASH_LITE.md) · [Case data](evaluation/gemini-flash-lite.json) · [Earlier pilot](docs/GEMINI_PILOT.md)

## Shared recruitment engine

[BeyondMatch](beyondmatch/README.md) supplies retrieval, qualification, preference, onboarding and static evidence checks to the FastAPI workspaces. The standalone Streamlit research app remains available. Its [benchmark report](beyondmatch/docs/local_improvements.md) summarizes the synthetic evaluation and local setup.

## Recruiter demo

Start the app and open [Recruiter Studio](http://127.0.0.1:8765/recruiter). Load the synthetic example, compare TF-IDF with evidence-aware ranking, then open the AWS requirement to see the source. Optionally add a responsibilities paragraph for local MiniLM. Open **Review job constraints** to compare confirmed conditions and move explicit conflicts last. Try the qualification alternative and inspect the FastAPI example in EvidenceGraph. Code signals leave résumé review flags intact.

- [Overview](http://127.0.0.1:8765/overview) introduces the workflow and its measured limitations.
- [Candidate Studio](http://127.0.0.1:8765/#opportunities) compares your evidence with three example roles or 60 synthetic BeyondMatch roles. Answer or skip work mode, city and company stage questions.
- [Engineering Lab](http://127.0.0.1:8765/lab) compares seven retrieval pipelines, separates technical and eligible relevance, and shows individual rankings and downloadable results.

**Did adaptive ordering reduce effort?** In the [integrated replay](evaluation/workflow.json), both adaptive and fixed order asked all three questions across 108 scenarios. The [earlier BeyondMatch replay](beyondmatch/docs/local_improvements.md) used different profiles and a different ranking function.

[Recruiter Studio screenshot](screenshots/recruiter-studio.png) · [EvidenceGraph example](screenshots/evidencegraph.png)

**Integrated ranking experiment.** Across four controlled, author-labelled cases, the evidence-aware ONNX run achieved **0.927 mean NDCG@3** versus **0.567** for hybrid retrieval. It ranked the strongest documented candidate first in **3 of 4** cases. This small study measures behavior on designed evidence contrasts. [Measured results](evaluation/unified-ranking-onnx.json) · [System architecture and limitations](docs/UNIFIED_ARCHITECTURE.md)

![EvidenceGuard architecture](docs/evidenceguard-architecture.svg)

[GitDiagram](https://gitdiagram.com/artimhaske34/evidenceguard) generates an interactive visualization from the repository. [Interview guide](docs/INTERVIEW_GUIDE.md) · [Portfolio and demos](docs/PORTFOLIO.md)

## Run

### First-time setup

Use Python 3.12 and open PowerShell in the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Enable local NLI for V5

Run once after installing the base dependencies. This downloads a pinned quantized model and tokenizer into the ignored `.nli` directory. Use an x86-64 CPU with AVX2. Runtime inference stays local.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-nli.txt
.\.venv\Scripts\python.exe local_nli.py
```

Both startup commands below use the model when installed. Missing weights leave the original checks available. See [V5 experiments and reproduction](docs/V5.md#reproduction) for the optional live evaluation.

Choose one startup command below. If the server is already running, press **Ctrl+C** in its terminal before switching modes.

### Start with Gemini on Windows

```powershell
.\start-gemini.ps1
```

The [launcher](start-gemini.ps1) uses `GEMINI_API_KEY` if supplied. Otherwise it reads the encrypted key at `%LOCALAPPDATA%\EvidenceGuard\gemini-key.dpapi` under the Windows account that saved it. It restores the previous environment on exit. Keep credentials out of the repository.

Open [EvidenceGuard](http://127.0.0.1:8765), select a source, tick the Gemini checkbox and click **Verify rewrite**. Local rules run first. If they cannot decide, the app sends the draft and selected source to `gemini-3.5-flash-lite` for that request. The result shows which path ran. Try synthetic text first.

The launcher retries once for HTTP 502, 503 or 504. To disable retries, run `$env:EVIDENCEGUARD_RETRIES = "0"` before startup. Set `EVIDENCEGUARD_MODEL` only to override the default model.

### Start locally without a Gemini key

```powershell
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8765 --no-access-log
```

Leave the Gemini checkbox unchecked for local verification. Use a single loopback worker and keep the server off shared networks.

### Try the app

Open [the local application](http://127.0.0.1:8765). Use **Load example**, or paste the [synthetic resume](fixtures/resume.txt) and [job description](fixtures/job.txt). Put one job requirement on each line and use **Required:** and **Preferred:** headings where appropriate. Check the extracted text before analyzing a PDF or DOCX. Editing extracted text switches its references to line numbers.

Open the [Engineering Lab](http://127.0.0.1:8765/lab) to inspect the published synthetic runs. Select an experiment, compare both arms, and filter the case explorer. Export the measured report as JSON. The lab reports offline runs separately from pending live and participant experiments.

Optional feedback is saved in `feedback.sqlite3`, configurable with `EVIDENCEGUARD_DB`. The browser stores the pseudonymous ID used to delete that browser's records. Use **Delete my saved feedback** before clearing site storage. The database includes any comments explicitly submitted. Leave personal details out of comments. Uploaded content, job text, and drafts are held for the request and current browser session. The app does not write them to the feedback database.

## Optional modules

[Set up local OCR, access controls and feedback retention](docs/VALIDATION.md#local-controls). Scanned PDFs require the optional OCR dependencies. The core app and offline benchmarks require no Gemini calls. With OCR enabled, Candidate and Recruiter Studios also accept JPG and PNG résumés.

## Reproduce

Run `python evaluate_reliability.py` and `python evaluate_operations.py` for the latest local checks. [Ranking, blind review and OCR instructions](docs/VALIDATION.md) cover the optional dependencies. Historical benchmark commands now write to the ignored `evaluation/reruns/` directory. Published reports stay unchanged.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
.\.venv\Scripts\python.exe evaluate_recruitment.py
.\.venv\Scripts\python.exe evaluate.py --split development
.\.venv\Scripts\python.exe evaluate.py --split heldout
.\.venv\Scripts\python.exe research_lab.py
.\.venv\Scripts\python.exe quality_gate.py --baseline evaluation/heldout.baseline.v1.json --output quality-gate.json
```

Install `playwright==1.66.0` to rerun the local form benchmark with `python form_benchmark.py --channel chrome`. Then rerun `python research_lab.py` to build a separate local report. The Lab continues to show the archived experiments. Test the optional Node client with `node --test integration/client.test.mts` on Node 24.

With explicit Gemini configuration, run `python routing_eval.py --split development --output routing-development.json` and `python live_compare.py --split development --output evaluation/live-development.jsonl`. Use `--clarified-only` to compare all five arms on paired clarification cases. These commands can incur provider charges. See the [upgrade methods and limitations](docs/ENGINEERING_UPGRADE.md).

The [reliability evaluation](docs/RELIABILITY_EVALUATION.md) reports the rules-v2 regression results and links to the blinded reviewer packet. It also documents an identical-draft Gemini comparison that reports misses and unsafe approvals directly.

The evaluation writes per-case and aggregate JSON files under `evaluation`. To reproduce the browser smoke test, install `playwright==1.66.0` and start the server with `EVIDENCEGUARD_DB` pointing to a fresh test database. Run `python tests/browser_smoke.py` with Edge installed. Pass `--channel chrome` to use Chrome.

- [Initial audit and acceptance checks](AUDIT.md)
- [Research contributions and measured impact](CONTRIBUTIONS.md)
- [Project progress and limitations](PROJECT_PROGRESS.md)
- [Independent engineering report](docs/ENGINEERING_REPORT.md)
- [Three-page PDF](output/pdf/EvidenceGuard-Engineering-Report.pdf)
- [Evaluation and failure analysis](docs/EVALUATION.md)
- [Research sources](docs/RESEARCH.md)
- [Consent, questionnaire, and usability session template](docs/USER_RESEARCH.md)
- [API and integration handoff](docs/HANDOFF.md)
- [Learning guide](docs/LEARNING_GUIDE.md)
- [Demo script](docs/DEMO.md)
- [Two-minute walkthrough](docs/TWO_MINUTE_DEMO.md)
- [Application screenshot](screenshots/application-input.png) and [rewrite review screenshot](screenshots/evidence-review.png)
- [Candidate desktop](screenshots/candidate-desktop.png) and [mobile](screenshots/candidate-mobile.png)
- [Lab desktop](screenshots/engineering-lab-desktop.png) and [mobile](screenshots/engineering-lab-mobile.png)
