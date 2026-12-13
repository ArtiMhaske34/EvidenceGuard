# Evaluation methodology

The expanded evaluation reports technical and eligible-candidate metrics separately. It tracks unjudged and unresolved pairs. See the [expanded results](local_improvements.md) and [independent review procedure](independent_review.md). The notes below explain the original fixture and common metric definitions.

Technical judgments for the synthetic catalog are stored separately from ranking code in data/relevance_labels.json. They were authored using fixture roles, without scoring output or hard eligibility checks. They are provisional and share the generator's domain assumptions.

| Grade | Rubric |
|---|---|
| 3 | Profile describes direct hands-on work and the domain toolkit |
| 2 | Profile describes direct domain work with more limited tooling detail |
| 1 | Related capability with credible transferable evidence |
| 0 | Insufficient technical relevance, including the coordinating hard negative |

Unlisted pairs count as grade zero in this fixture. In real evaluation, obtain pooled judgments for unseen results and maintain a separate audit of unjudged pairs. Use multiple blinded raters. Keep technical relevance separate from compensation, education rules, preferences and the coordination outcome.

Precision uses K as its denominator, so returning fewer than K can lower precision. Recall and NDCG use all positive technical judgments, including profiles outside the hard eligibility filter. NDCG uses exponential gains and a log2 position discount. Eligibility violations and soft preference mismatches are measured among returned top-K results. Unknown preferences are excluded as mismatches. False exclusion means a judged-relevant eligible pair is absent from the entire returned list. This exact-search demo does not gate candidates via an approximate shortlist.

Latency is measured with a monotonic clock per job in one process. Model caches may be shared across pipelines. Numbers are suitable for diagnostics, with no production SLA inference. Estimated cloud costs live in AI Economics. Local benchmark calls use no paid network inference.

The onboarding replay masks known soft preferences, simulates adaptive and fixed field ordering, then measures questions until the ordered top K matches the ranking with all known preferences. Profiles without eligible jobs are omitted. Replay measures ranking stability, with no direct measure of user experience.

## Evidence review rubric

Review each claim and its retrieved snippets for source location accuracy, specificity to the claim, distinction between imports and implementation, and uncertainty appropriate to the artifact. Mark each criterion pass, fail or unclear, citing the displayed source and line. Code rules are tested against synthetic fixtures. Independent explanation-quality scores require reviewer judgments.
