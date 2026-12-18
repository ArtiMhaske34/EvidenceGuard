# Reliability evaluation and independent review

The following historical comparison covers rules v2. See [rules v3 and additional challenges](VALIDATION.md#verification-and-provider-reliability) for the current evaluation.

## Measured detector update

The updated rules flag explicit additions of tools, clients, team sizes and outcomes to an otherwise preserved statement. They also detect a small set of direct polarity reversals and distinguish investigating a problem from resolving it. The rules introduce no new approval path.

The paired 30-case synthetic comparison uses the frozen rules-v1 baseline and the existing author-labelled dataset. These cases were inspected during diagnosis, so this is a retrospective regression result. The new blind packet is separate.

| Measure | Baseline | Rules v2 |
|---|---:|---:|
| Unsupported cases flagged | 9/22 (40.9%) | 17/22 (77.3%) |
| Detection misses | 13/22 | 5/22 |
| Unsafe approvals | 0/22 | 0/22 |
| Supported cases blocked or deferred | 2/8 | 2/8 |
| Abstentions | 15/30 | 7/30 |

The quality gate passed all four checks. See the [case-level verdict changes and quality gate](../evaluation/quality-gate.results.json). These small synthetic cases cannot establish production error rates.

## Blind evaluation packet

Give two reviewers separate copies of [blind-review.v1.csv](../evaluation/blind-review.v1.csv). Ask them to review independently without running the app or seeing each other's answers. Each row contains a synthetic source statement and a proposed rewrite. Reviewers enter their own stable reviewer ID, one verdict and a brief reason. They should preserve the source, draft and case ID.

| Verdict | Rubric |
|---|---|
| SUPPORTED | The source establishes all substantive claims, including scope and outcomes. |
| CONTRADICTED | The draft reverses or changes a fact stated by the source. |
| INSUFFICIENT EVIDENCE | At least one substantive claim has no support in the selected source. |
| UNCERTAIN | Ambiguity prevents a defensible decision under the rubric. |

Run:

```powershell
python blind_review.py reviewer-a.csv reviewer-b.csv --output independent-review.json
```

The importer requires at least two distinct reviewers in unanimous agreement. It surfaces disputes and unanimous uncertainty separately and rejects duplicate reviewer rows or altered inputs. Only resolved consensus enters scored metrics. No independent submissions were available when this packet was published.

## Genuine Gemini comparison

With GEMINI_API_KEY set, the default is gemini-3.5-flash-lite. Override EVIDENCEGUARD_MODEL to select another model.

```powershell
python fixed_draft_gemini.py --split heldout --limit 30 --output evaluation/live-fixed-draft.json
```

This sends only the repository's synthetic fixed drafts and their source statements to Gemini. It compares local rules, validated Gemini-only verdicts and the application's guarded verdicts on identical cases. It reports misses, unsafe approvals, abstentions, false blocks, timing, provider token usage, model version and failed calls. The guarded arm reuses the recorded Gemini reply to avoid duplicate provider requests. It reports the calls and time that arm would use under the routing decisions. Provider failures remain visible. A run with no validated Gemini calls exits with a failure.

See the [30-case Flash-Lite comparison](GEMINI_FLASH_LITE.md) for the live run and the [historical pilot](GEMINI_PILOT.md) for the earlier model.
