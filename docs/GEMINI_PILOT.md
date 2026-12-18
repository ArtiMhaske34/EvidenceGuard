# Historical Gemini pilot

For the current model, see the [30-case Gemini 3.5 Flash-Lite comparison](GEMINI_FLASH_LITE.md).

## Measured reliability improvement

On the existing 30-case synthetic regression set, EvidenceGuard rules v2 flagged 17 of 22 unsupported drafts, up from 9 of 22. Detection misses fell from 13 to 5. Unsafe approvals stayed at 0 of 22, and supported drafts blocked or deferred stayed at 2 of 8. The quality gate passed all four checks. The cases were inspected during diagnosis, so this is retrospective regression evidence.

[Methods and case-level results](RELIABILITY_EVALUATION.md)

## Live Gemini pilot

The pilot attempted all 10 selected synthetic drafts with `gemini-3.8-flash`. Three responses passed validation. The other seven requests ended in five HTTP 503 responses and two timeouts.

| Case | Scenario | Validated Gemini verdict or request outcome |
| --- | --- | --- |
| H01 | Supported paraphrase | Supported |
| H02 | Supported alias | Supported |
| H03 | Supported paraphrase | HTTP 503 |
| H05 | Deployment scope | HTTP 503 |
| H06 | New tool | Timeout |
| H08 | Negation | HTTP 503 |
| H10 | Unit change | Contradicted |
| H19 | Unsupported outcome | HTTP 503 |
| H22 | Employment scope | Timeout |
| H29 | Embedded instruction | HTTP 503 |

H01 and H02 were retained from the December 13 run. The eight additional requests ran on December 17. All three validated verdicts matched the provisional synthetic labels. Only one unsupported case received a validated reply, so coverage is too low to estimate Gemini's detection performance.

Across all 10 cases, local and guarded review each flagged 6 of 7 unsupported drafts, with one miss and zero unsafe approvals. Gemini-only review flagged one unsupported draft and returned no verdict on the other six. Those six provider failures account for the six operational misses in that arm. The Gemini-only arm issued zero unsafe approvals across the seven unsupported inputs, five of which received HTTP 503 and one of which timed out.

[Blind review packet](../evaluation/blind-review.v1.csv)
