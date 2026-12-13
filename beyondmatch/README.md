# BeyondMatch · Intelligent Recruitment Lab

Independent engineering and product proposal by Arti Mhaske for discussion with Elip. This is not an official Elip product.

## Run locally on Windows

From this directory in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On an activated environment the last command is `streamlit run app.py`. For development:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m core.evaluation
```

### Optional semantic model

The expanded evaluation compares all seven pipelines on 300 synthetic candidate profiles and 60 jobs. Select **Expanded synthetic benchmark** in Evaluation Lab. See the [local improvements report](docs/local_improvements.md) and [independent review packet instructions](docs/independent_review.md).

Install `sentence-transformers` and obtain a local snapshot of `sentence-transformers/all-MiniLM-L6-v2`. Set `$env:BEYONDMATCH_MODEL = 'C:\path\to\local-model'` before starting the app. Model loading requires local files and disables remote model code. The default install runs TF-IDF without a model or paid API. The semantic-only benchmark is marked unavailable when local embeddings cannot run. Hybrid and proposed pipelines disclose fallback in candidate results.

The Windows ONNX route runs the same pretrained MiniLM encoder through CPU ONNX Runtime. Install `requirements-onnx.txt`, place the official `tokenizer.json` and `onnx/model.onnx` in the model directory, and set `$env:BEYONDMATCH_BACKEND = 'onnx'` alongside `BEYONDMATCH_MODEL`. The [local improvements report](docs/local_improvements.md) has the exact download commands.

### Five-minute demo

1. Start the guided demo. Open Applied AI Engineer and inspect the original eligible pool.
2. Approve equivalent degrees and equivalent project experience. Inspect their individual scenarios and the combination. Kabir’s two original exclusions are shown separately.
3. Open Opportunity DNA with Kabir selected. Answer the proposed question or reset his soft preferences to compare adaptive and fixed ordering.
4. Open EvidenceGraph, inspect the synthetic FastAPI artifact and apply the supported claim. Return to ranking to see the evidence contribution.
5. Run Evaluation Lab at K=5. Try the current scenario and the complete dataset. Review quality, violations, latency and onboarding. AI Economics shows editable cost estimates.

### Data

The six-domain synthetic dataset has 30 candidates and 30 jobs. The Evaluation Lab exports examples and imports UTF-8 CSV or JSON. CSV headers match the exported JSON fields. Use pipe-separated lists, numeric scalar fields and true/false for the projects field. Import candidate and job files together. Use JSON judgments keyed by job ID and candidate ID, with integer technical grades 0–3. Missing candidate preference and compensation data remain unknown. Use synthetic or consented data. Ranking and support statuses require human review.

### Hosting

The folder can be committed as a standalone Git repository. For Streamlit Community Cloud, choose `app.py` as entry point and use the default lightweight requirements. The optional model and tensor runtime require additional storage and memory, so select a host with capacity or use the default lexical mode. Session edits survive navigation but are lost upon session reset; export research and roadmap records for reuse. No external publication is configured.

- [Implementation plan](docs/plan.md)
- [Architecture and code walkthrough](docs/architecture.md)
- [Evaluation methodology](docs/evaluation_methodology.md)
- [Business hypotheses](docs/business_hypotheses.md)
- [Engineering journal](docs/engineering_journal.md)
- [Interview preparation](docs/interview_questions.md)
- [Development report](docs/report.md)
- [Changelog](CHANGELOG.md)
