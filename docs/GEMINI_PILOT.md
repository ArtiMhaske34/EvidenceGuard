# EvidenceGuard evaluation snapshot

## Measured reliability improvement

On the existing 30-case synthetic regression set, EvidenceGuard rules v2 flagged 17 of 22 unsupported drafts, up from 9 of 22. Detection misses fell from 13 to 5. Unsafe approvals stayed at 0 of 22, and supported drafts blocked or deferred stayed at 2 of 8. The quality gate passed all four checks. The cases were inspected during diagnosis, so this is retrospective regression evidence.

[Methods and case-level results](RELIABILITY_EVALUATION.md)

## Live Gemini pilot

EvidenceGuard validated two live responses from `gemini-3.8-flash` on synthetic fixed drafts. Both cases were supported rewrites and Gemini returned SUPPORTED for each. These cases verify the live integration and response validation.

The exploratory 30-case run returned 2 validated responses, 18 timeouts and 10 HTTP errors. Targeted retries confirmed that the daily free-tier quota was exhausted. This run cannot establish Gemini's unsupported-claim detection performance.

The focused pilot will retain H01 and H02 and attempt eight cases covering a supported paraphrase, deployment scope, a novel tool, negation, a unit change, an unsupported outcome, employment scope and an embedded instruction. The selected cases are H03, H05, H06, H08, H10, H19, H22 and H29. Their Gemini verdicts are pending. The existing labels are author-assigned synthetic judgments. Independent review uses a separate blind packet.

[Blind review packet](../evaluation/blind-review.v1.csv)
