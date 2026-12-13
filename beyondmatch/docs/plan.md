# Implementation plan

- [x] P0: validate shared Candidate and Job records, then generate deterministic synthetic fixtures and separate provisional judgments.
- [x] P0: implement TF-IDF, optional local embeddings, eligibility, scenarios and executable evaluation. Test these before expanding the interface.
- [x] P1: connect shared active job and candidate to preference elicitation and source-linked evidence.
- [x] P2: add simulations, editable research, roadmap and journal, then smoke-test the app.
- [x] Record actual test and benchmark results and prepare local launch instructions.
- [ ] Exercise the optional local embedding path with installed weights and collect independently reviewed judgments.

Streamlit is the presentation layer. Python modules handle validation, ranking and simulation independently. Session state carries the active job and candidate; research edits can be exported. Exact cosine search suits 30 records. Python 3.12 is available; dependency installation and model availability are the first environmental checks.
