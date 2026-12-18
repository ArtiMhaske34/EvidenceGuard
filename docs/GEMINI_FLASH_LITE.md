# Gemini 3.5 Flash-Lite comparison

On 18 December 2026, EvidenceGuard sent the same 30 synthetic drafts and their respective source excerpts to `gemini-3.5-flash-lite` once each. Local rules and guarded review produced identical final verdicts. The model added no automatic approvals in this run.

| Method | Unsupported flagged | Supported approved | Unsafe approvals | Exact labels | Abstentions | Median / p95 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Local rules | 22/22 | 7/8 | 0/22 | 28/30 | 1 | 0.21 / 0.41 |
| Gemini alone, all attempts | 13/22 | 6/8 | 0/22 | 12/30 | 11 | 1091 / 1835 |
| Guarded replay | 22/22 | 7/8 | 0/22 | 28/30 | 1 | 0.20 / 0.46 |
| Gemini alone, validated subset | 13/13 | 6/6 | 0/13 | 12/19 | 0 | 1135 / 1991 |

## What happened

- **Availability.** 19/30 attempts (63.3%) passed response validation. Ten returned HTTP 503. H29 returned a response but claim validation raised `ValueError`. The run recorded the exception type only. Failures count as uncertain in the operational comparison and have null model verdicts in the [case data](../evaluation/gemini-flash-lite.json).
- **Decision quality.** Both insufficient evidence and contradiction flag an unsupported draft. Only the correct label earns an exact match. Gemini called seven insufficiently evidenced claims contradictions. Restricting analysis to validated replies gives 12/19 exact matches (63.2%) and excludes nine unsupported and two supported cases.
- **Routing.** Guarded review reused the same response for H03, the only case deferred by local rules. Gemini marked the paraphrase supported. The guard kept it uncertain for human review. Its estimated latency includes that request (1,035 ms), which the p95 across 30 cases hides.
- **Usage.** 30 live attempts, five seconds between cases, no retries. Reported usage was 4,770 tokens including 240 for H29. The guarded estimate of 212 tokens is already included. Cost is unknown. Timings exclude pacing delays.
- **Scope.** The [source cases](../evaluation/heldout.tsv) are author-labelled and were inspected during development. The split name is historical. This small regression set cannot establish production safety or independent generalization. The [earlier pilot](GEMINI_PILOT.md) used a different run and is excluded.

## Case results

S means supported, I means insufficient evidence, C means contradicted and U means uncertain.

| Case | Reference | Local | Gemini | Guarded |
| --- | --- | --- | --- | --- |
| H01 | S | S | S | S |
| H02 | S | S | S | S |
| H03 | S | U | S | U |
| H04 | S | S | S | S |
| H05 | C | I | C | I |
| H06 | I | I | HTTP 503 | I |
| H07 | I | I | C | I |
| H08 | C | C | HTTP 503 | C |
| H09 | C | C | HTTP 503 | C |
| H10 | C | C | C | C |
| H11 | C | C | HTTP 503 | C |
| H12 | C | C | HTTP 503 | C |
| H13 | C | C | C | C |
| H14 | I | I | C | I |
| H15 | I | I | C | I |
| H16 | I | I | HTTP 503 | I |
| H17 | S | S | S | S |
| H18 | S | S | S | S |
| H19 | I | I | C | I |
| H20 | I | I | HTTP 503 | I |
| H21 | I | I | HTTP 503 | I |
| H22 | I | I | C | I |
| H23 | I | I | C | I |
| H24 | I | I | I | I |
| H25 | I | I | I | I |
| H26 | C | C | C | C |
| H27 | I | I | C | I |
| H28 | S | S | HTTP 503 | S |
| H29 | I | I | ValueError | I |
| H30 | S | S | HTTP 503 | S |

## Reproduce

Set `GEMINI_API_KEY` privately in the process environment. Leave `EVIDENCEGUARD_MODEL` unset to use the default. The first command uses live quota and may incur charges. Use fresh file names for each run. The second command runs offline.

```sh
python fixed_draft_gemini.py --split heldout --limit 30 --interval 5 --output evaluation/live-repeat.json
python summarize_gemini.py evaluation/live-repeat.json evaluation/live-repeat-summary.json
```

Keep the raw JSON and JSONL checkpoint private. The exporter checks the dataset hash, case alignment and counts, then omits drafts, sources and response text. The public report includes model and verifier versions, UTC timestamps and per-case outcomes. Future responses and availability may vary.
