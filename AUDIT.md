# Initial audit

The workspace contained only an unborn Git repository. Git had no tracked files, commits, or remotes. The attached brief was the only project material available. The contribution plans, starter, evaluation inputs, results, README and requirements could therefore not be inspected or reused. All ten findings remain unverified against the original prototype.

| Reported issue | Hypothesized cause to test | Acceptance check |
|---|---|---|
| Hardcoded metrics | Literal report values | Recompute counts and rates from predictions |
| Unknown technologies | Closed vocabulary | Preserve and test free-form terms |
| Reversed negation | Token overlap | Block or escalate polarity changes |
| Number and unit swaps | Independent token checks | Bind values to units and preserve context |
| Paraphrases blocked | String equality | Accept narrowly verified equivalents |
| Too much manual review | Flat queue | Show actionable exceptions before approval |
| Feedback lost | UI-only state | Read back feedback after reopening the database |
| Stale verification | Missing input binding | Clear results on edit and bind approval to checked text |
| Semantic reasoning absent | No provider boundary | Optional structured provider with safe failure |
| Weak benchmark | Shared or sparse examples | Separate scenario families and report sample counts |

The smallest workflow takes a resume and a job description, exposes source evidence, asks about one high-priority gap, checks an editable rewrite and exports it after approval. Use extractors for provenance, conservative rules for exact facts, and a structured model for optional semantic review. Keep feedback in a separate local database.
