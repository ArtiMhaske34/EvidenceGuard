# Architecture and code walkthrough

| Location | Responsibility |
|---|---|
| app.py | Navigation, active scenario and candidate, intake, technical views and experiment exports |
| panels.py | Business models, research register, roadmap and journal views |
| core/dataset.py | Deterministic fixture construction and validated import |
| core/matching.py | Shared schemas, exact retrieval, eligibility, scoring and Pareto comparison |
| core/intelligence.py | Opportunity ranking, adaptive questions and source-linked evidence |
| core/evaluation.py and onboarding.py | Graded retrieval metrics, latency and simulated onboarding |
| core/economics.py | Recruitment funnel and estimated monthly AI costs |

## Matching and scenarios

`eligibility(candidate, job)` returns failed constraints and unknown checks. Salary above budget blocks the match. An unknown expectation survives with a review flag. Hard dealbreakers are excluded before sorting proposed ranks. FastAPI is a required skill in the demo. Kabir has zero professional years, 2.5 project years and an Electronics degree. Opening the degree category alone leaves the two-year experience requirement unmet; applying both approved changes clears both blocks. Inspect the failed-constraint list before debugging score weights.

The default score is 55% technical relevance, 20% preferred skill coverage, 20% soft preference fit and 5% evidenced essential skills. At technical fit .8, skill coverage 1, preference .5 and evidence 1, the score is .79. TF-IDF uses smoothed document frequency and sparse term counts. Optional dense embeddings are normalized, so their dot product is cosine similarity. For N texts with T total tokens, lexical vector construction takes O(T) space and time. Dense comparison costs O(Nd) for dimension d. Sorting costs O(N log N). Three flexible policies produce at most eight scenarios. Updating the evidence signal is explicit. With a larger corpus, measure retrieval costs before moving to an indexed vector store.

## Opportunity DNA

`recommendations` measures separate skill, preference, technical and evidence signals. `question_plan` enumerates possible answers to the remaining questions. It compares ordered shortlists under uniform answer probabilities and picks the field that leaves the least expected shortlist uncertainty. The lookup of technical scores is shared across simulations. The answer catalog limits each field to six options, so three unresolved fields require up to 216 rankings. A field can be skipped or reset. Uniform priors and sparse eligible pools can limit gains.

## EvidenceGraph

`read_artifact` accepts UTF-8 text, Markdown, RST, Python or notebook sources. `evidence_graph` retrieves relevant lines and uses static AST locations to distinguish imports and implementation. A direct FastAPI constructor reference supports an implementation claim. A standalone import is partial evidence. A prose reference to a benchmark is a reported result. Local semantic search can add related snippets. Similarity alone does not change evidence status. Lines are flattened across notebook cells. A reviewer must check semantic context, scope, attribution and production claims. For false positives, inspect the code line and AST classification.

## Simulators

`funnel` computes expected registrations through placements capped by demand. At 200 exposures, 50% registration, 50% activation, 50% introductions and 50% hiring, there are 12.5 modeled placements before demand caps. `inference` multiplies cache misses by reviews per request and prices tokens per million. If 500 missed requests each review 100 candidates, 50,000 review calls are modeled. Review pricing and infrastructure are editable. There is no paid provider dependency.

## Engineering decisions

Dataclasses keep shared schemas inspectable. The import boundary validates uploaded fields. Exact retrieval avoids FAISS and a separate service at demo scale. A stateless core supports command-line evaluation. Streamlit session state and JSON exports suit independent short experiments. Durable accounts, encrypted multi-user storage and provider adapters would require separate product decisions.
