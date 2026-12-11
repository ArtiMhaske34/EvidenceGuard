# Learning guide

For the new reliability exercises, run the commands in [the upgrade guide](ENGINEERING_UPGRADE.md). In the Lab, inspect F06-f20 to see why a wrapped select label leaked option text into the classifier. Compare that with a case where a missing professional duration stays blank. Add a clean-room development fixture before changing label extraction, and preserve the current hold-out snapshot. Then examine a light-model timeout test and explain why a second failure must end in uncertainty after one escalation.

## 1. Recover evidence from a document

`documents.extract` validates size and signature, then converts the document into an editable text stream and references. PDFs use layout spacing to propose an order. DOCX uses block-order paragraphs and table cells. The API signs the extracted text and references together. Once the text changes, the app falls back to line references so the candidate can still locate quotations.

**Verify yourself.** Upload a two-column resume with one fact per column and check the extracted text. Try a scanned page. Compare a plain-text version with the original and check what happens after editing.

**Interview question.** What evidence would justify a more advanced layout model, and how would you tell whether it helps?

## 2. Model relevance and eligibility separately

`evidence_profile` captures sections and provenance. `requirements` extracts lines and priority from headings. `match_requirement` applies exact phrases and reviewed aliases. Status and explanation depend on the evidence category. Separate eligibility checks support explicit graduation cohorts and narrowly phrased professional experience. Clarifications add candidate-attested examples as separate evidence.

**Verify yourself.** Try a skill in the Skills section, then move it to a Projects section. Try the same skill inside a negated sentence. See why a four-year professional requirement stays unresolved for project evidence.

**Interview question.** How would you use similarity to retrieve possible evidence without letting a similarity score decide whether a statement is true?

## 3. Verify candidate-controlled changes

`verify` tries a small set of local equivalence comparisons and deterministic risk rules. When explicitly enabled, Gemini can return atomic claims. `validate_claims` checks the structure, draft coverage and quoted sources. The app requires locally established support for the final approval. This keeps the semantic integration useful for investigation while its reliability is unmeasured.

**Verify yourself.** Try rewriting a harmless verb, changing a number, adding a tool and adding production scope. Change the text after a successful check and see whether approval is disabled.

**Interview question.** Why is a valid source ID or exact quotation still insufficient to establish entailment?

## 4. Protect user decisions and use feedback carefully

The verification API signs the checked snapshot. The frontend tracks revisions and drops old results. Optional feedback uses SQLite and records consent at submission. The developer can mark reproduced failures and manually write a synthetic regression. Ratings provide a pointer to investigate.

**Verify yourself.** Save demo feedback, restart the app, check that it is still present and delete it from the original browser. Try editing a checked snapshot through the API.

**Interview question.** What state would need to move to the server if a candidate opened the same application review in two tabs or devices?

## 5. Evaluate the experiment

`evaluate.run` reads labels from TSV, executes the verifier and stores per-case outcomes. `metrics` derives a confusion matrix, counts abstentions and measures timing. False blocks matter because a system that abstains broadly adds review work. The held-out author overlap limits the independence of the estimate.

**Verify yourself.** Read H03, H04 and H05 in the output. Predict the effect of changing a single verdict on precision and recall, then check with the metric test. Write a new synthetic family with labels before examining verifier output.

**Interview question.** How would you design a paired test that detects a decrease in review time while guarding against a rise in unsafe approvals?

## 6. Read a comparison as an experiment

`research_lab.build` runs both arms on the same input IDs. For layout analysis it renders known facts into paired synthetic documents, compares normalized text by edit distance, and measures both fact recovery and source classification. The lab uses those computed values directly. A skipped live experiment has no score.

**Verify yourself.** Filter the layout experiment to A02 and A04. Identify which facts became missing and which lines changed order. Then look at a held-out rewrite and check whether a missing detection was an unsafe acceptance or an abstention.

**Interview question.** How would you improve the reference labels and document diversity so the observed gains say more about real applications?
