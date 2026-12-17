# EvidenceGuard · Evidence-Grounded Recruitment Intelligence System

EvidenceGuard is an independent research prototype for evidence-first application review and candidate comparison. It connects EvidenceGuard's source-linked résumé findings with BeyondMatch retrieval so a reviewer can distinguish a skill-list mention from documented work. The prototype has no affiliation with Rezifi or Elip.

**What changed in validation**

| Check | Measured result | Scope |
|---|---|---|
| [Ranking](evaluation/scale.json) | 0.850 technical vs 0.277 eligible NDCG@5 | 20 reserved jobs and 100 profiles within a 300 × 60 synthetic benchmark |
| [Scanned PDFs](evaluation/scan-tesseract.json) | 27 → 32 of 36 exact facts | Three synthetic résumés across four layouts each |
| [Rewrite verification](evaluation/reliability-v3.json) | 13 → 5 → 0 misses, zero unsafe approvals across 22 unsupported drafts | Previously inspected regression cases. Rules v3 flagged 6 of 8 additional unsupported challenges. |

The ranking experiment uses provisional scenario grades. A high technical score can coexist with poor eligibility alignment. [Methods, negative results and remaining risks](docs/VALIDATION.md) · [Validation screenshot](screenshots/validation.png) · [Historical verifier study](docs/RELIABILITY_EVALUATION.md)

**Live Gemini pilot.** Three of ten synthetic cases returned validated replies, including one correctly flagged contradiction. The other seven requests returned HTTP 503 or timed out. [Case results and limitations](docs/GEMINI_PILOT.md)

## Shared recruitment engine

[BeyondMatch](beyondmatch/README.md) supplies retrieval, qualification, preference, onboarding and static evidence checks to the FastAPI workspaces. The standalone Streamlit research app remains available. Its [benchmark report](beyondmatch/docs/local_improvements.md) summarizes the synthetic evaluation and local setup.

## Recruiter demo

Start the app and open [Recruiter Studio](http://127.0.0.1:8765/recruiter). Load the synthetic example, compare TF-IDF with evidence-aware ranking, then open the AWS requirement to see the source. Try the qualification alternative and inspect the FastAPI example in EvidenceGraph. Code signals leave résumé review flags intact.

- [Overview](http://127.0.0.1:8765/overview) introduces the workflow and its measured limitations.
- [Candidate Studio](http://127.0.0.1:8765/#opportunities) compares your evidence with three example roles or 60 synthetic BeyondMatch roles. Answer or skip work mode, city and company stage questions.
- [Engineering Lab](http://127.0.0.1:8765/lab) compares seven retrieval pipelines, separates technical and eligible relevance, and shows individual rankings and downloadable results.

**Did adaptive ordering reduce effort?** In the [integrated replay](evaluation/workflow.json), both adaptive and fixed order asked all three questions across 108 scenarios. The [earlier BeyondMatch replay](beyondmatch/docs/local_improvements.md) used different profiles and a different ranking function.

[Recruiter Studio screenshot](screenshots/recruiter-studio.png) · [EvidenceGraph example](screenshots/evidencegraph.png)

**Integrated ranking experiment.** Across four controlled, author-labelled cases, the evidence-aware ONNX run achieved **0.927 mean NDCG@3** versus **0.567** for hybrid retrieval. It ranked the strongest documented candidate first in **3 of 4** cases. This small study measures behavior on designed evidence contrasts. [Measured results](evaluation/unified-ranking-onnx.json) · [System architecture and limitations](docs/UNIFIED_ARCHITECTURE.md)

![EvidenceGuard architecture](docs/evidenceguard-architecture.svg)

[GitDiagram](https://gitdiagram.com/artimhaske34/evidenceguard) generates an interactive visualization from the repository. [Interview guide](docs/INTERVIEW_GUIDE.md) · [Portfolio and demos](docs/PORTFOLIO.md)

## Run

Python 3.12 is the tested runtime. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8765 --no-access-log
```

Open [the local application](http://127.0.0.1:8765). Use **Load example**, or paste the [synthetic resume](fixtures/resume.txt) and [job description](fixtures/job.txt). Put one job requirement on each line and use **Required:** and **Preferred:** headings where appropriate. Check the extracted text before analyzing a PDF or DOCX. Editing extracted text switches its references to line numbers.

Open the [Engineering Lab](http://127.0.0.1:8765/lab) to inspect the published synthetic runs. Select an experiment, compare both arms, and filter the case explorer. Export the measured report as JSON. The lab reports offline runs separately from pending live and participant experiments.

The default workflow runs locally. For experimental semantic review, set `GEMINI_API_KEY` and `EVIDENCEGUARD_MODEL` in the server environment before startup. The checkbox authorizes sending the draft and selected source text to Gemini for that verification request. Test with synthetic text first. Use a single loopback worker. Keep that server off shared networks.

Optional feedback is saved in `feedback.sqlite3`, configurable with `EVIDENCEGUARD_DB`. The browser stores the pseudonymous ID used to delete that browser's records. Use **Delete my saved feedback** before clearing site storage. The database includes any comments explicitly submitted. Leave personal details out of comments. Uploaded content, job text, and drafts are held for the request and current browser session. The app does not write them to the feedback database.

## Optional modules

[Set up local OCR, access controls and feedback retention](docs/VALIDATION.md#local-controls). Scanned PDFs require the optional OCR dependencies. The core app and published benchmarks require no Gemini calls.

## Reproduce

Run `python evaluate_reliability.py` and `python evaluate_operations.py` for the latest local checks. [Ranking, blind review and OCR instructions](docs/VALIDATION.md) cover the optional dependencies. The older commands below regenerate historical filenames using the current code. Use a separate checkout to keep their archived contents unchanged.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
.\.venv\Scripts\python.exe evaluate_recruitment.py
.\.venv\Scripts\python.exe evaluate.py --split development
.\.venv\Scripts\python.exe evaluate.py --split heldout
.\.venv\Scripts\python.exe research_lab.py
.\.venv\Scripts\python.exe quality_gate.py --baseline evaluation/heldout.baseline.v1.json --output quality-gate.json
```

Install `playwright==1.66.0` to rerun the local form benchmark with `python form_benchmark.py --channel chrome`. Then rerun `python research_lab.py` to publish the results in the Lab. Test the optional Node client with `node --test integration/client.test.mts` on Node 24.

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
