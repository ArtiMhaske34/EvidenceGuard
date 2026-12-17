# Context and constraint review

## What to try

In Recruiter Studio, load the synthetic example and compare first without conditions. Open **Review job constraints** and enter a two-year professional minimum. Report one year for a candidate under **Conditions, clarification and EvidenceGraph**. Leave another blank. Enable conflict ordering and compare again. Inspect the unchanged technical score, review flags and the original ordering. Missing conditions stay open. This is an optional review aid. Never use it to automatically reject an applicant.

The pay fields must use a common currency and period. Exclusions match exact comma-separated values ignoring case. Years, minimum pay and exclusions are supplied explicitly. The app never derives professional tenure from projects. The synthetic experiment counts project years only when the benchmark role expressly permits that alternative. Qualification comparisons remain separate. A technically strong candidate can still have missing credentials or skills.

## Component results

Run `python evaluate_context.py` using the [local model setup](VALIDATION.md#ranking-and-weight-selection). The [report](../evaluation/context-ranking.json) includes a pooled 18,000-pair diagnostic and the 2,000-pair split below. Four job families provide 8,000 fitting pairs. The other two families were previously reserved for weight selection. Their errors have now been inspected during development. These are retrospective synthetic comparisons. No human labels were collected.

| Method | Technical NDCG@5 | Eligible NDCG@5 |
|---|---:|---:|
| TF-IDF | 0.300 | 0.136 |
| Skill query MiniLM | 0.150 | 0.061 |
| Responsibilities vs project statements only | 0.000 | 0.000 |
| Responsibilities and skills, raw context MiniLM | 0.099 | 0.049 |
| Context similarity with explicit no-experience rule | 0.850 | 0.316 |
| Previous evidence blend | 0.850 | 0.277 |
| Previous blend with conflict ordering | 0.917 | 0.880 |
| Context and evidence blend with conflict ordering | 0.953 | 0.909 |
| Logistic model with conflict ordering | 0.938 | 0.891 |

**Why raw retrieval struggled.** A coordinator can repeat the exact job brief when describing someone else’s work. Introductory sessions repeat the tool list. Responsibilities alone and a sentence filter both failed on the reserved jobs. Context queries now join the responsibilities paragraph with technical requirements. The contextual corpus combines selected project and employment sentences with listed tools. Contact, education and OCR-only sources are excluded from this contextual document. The first 256 tokens are used by the local ONNX encoder. Role context is optional and should contain only job-relevant information.

**Where the gains came from.** A rule scales similarity by 0.25 when no attributable project statement survives and a source ends in an explicit declaration of no project, hands-on or practical experience. The UI exposes the raw value when adjusted. This manually chosen rule was motivated by the benchmark's repeated wording. It may misinterpret quoted statements or scope. It does not infer inexperience from silence. The main improvement in eligible relevance comes from placing explicit conflicts last, then ordering within each group by technical score. Unknown conditions are kept visible and never penalized. Evaluation uses the same underlying structured conditions plus other eligibility rules, so substantial gains are expected by construction. These results cannot establish real-world performance or demographic fairness.

**Trained baseline.** A regularized logistic classifier predicts whether a provisional grade is at least two using TF-IDF, skill-only MiniLM, rule-adjusted contextual similarity and evidence coverage. It uses an intercept, 1,200 full-batch gradient steps, learning rate 0.8 and L2 strength 0.002 excluding the intercept. No IDs or eligibility labels are model inputs. At a 0.5 threshold it identified 310 of 700 positives with zero false positives among 1,300 negatives. Recall is only 44.3% despite high ranking scores. The classifier remains offline. No threshold controls decisions.

## Reliability and independent review

`python evaluate_challenges.py` regenerates the current comparison. The [v3 snapshot](../evaluation/verifier-stress-3.json) and [v4 snapshot](../evaluation/verifier-stress-4.json) use the same hashed inputs. Six tools repeat twelve authored transformations. Ownership, tool changes, instrumentation substitutions and unsupported scope now receive explicit checks. A narrow writing paraphrase preserves the object. Detection improved from 24 to 48 of 48 unsupported variants. Six of 24 supported variants still required review. These cases informed tuning. Three of 21 unsupported development examples were still missed and two of nine supported ones were deferred. No unsafe approvals were observed on those development examples.

Follow [blind packet instructions](VALIDATION.md#independent-review). The reviewer tool now calculates tie-aware NDCG@5 only for jobs with unanimous pair grades and at least one positive. This reports rankings within each eight-profile sample. Disputed jobs are excluded, which can bias estimates. Independent people must supply the grades. The sample checks cannot establish consent, factual employment history or authorship.

Passive statements now ask about personal contribution. Eight paired tests check self-attested clarification and contact-label changes. This does not eliminate phrasing bias. Candidate Studio defaults to fixed question order because adaptive order has not demonstrated lower effort.

The [provider recheck](../evaluation/provider-recheck.json) attempted H03 and H05 and stopped after two timeouts. Five cases were untouched. The original validated coverage stays at three of ten. `python pilot_recheck.py` is an optional live run requiring environment credentials and a model. It can consume provider quota. Timeout token usage and cost are unknown even when recorded token counters are zero.

## OCR and operational boundaries

With [local OCR configured](VALIDATION.md#local-ocr), standalone PNG and JPEG résumés support EXIF orientation and bounded resizing. `python evaluate_images.py` measured [15 of 16 normalized lines](../evaluation/image-ocr.json) using Tesseract. A low-resolution variant lost one line match. This test covers one synthetic page under four transformations. The separate scanned-PDF result remains 32/36 exact facts. Check text manually. Mixed scanned and selectable pages, handwriting and multilingual performance remain unresolved.

The API limits expensive extraction, verification, ranking and recommendation calls to four simultaneous operations per process. Excess requests receive HTTP 429 and a retry hint. This protects a local demo from bursts. It provides no distributed rate limits, identity isolation or public hosting guarantees.
