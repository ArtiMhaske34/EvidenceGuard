# Reliability upgrade

The prior suite reproduced 31 passing Python tests and 91 synthetic scenarios. Layout-aware extraction recovered 28/28 facts versus 20/28 with plain extraction. Held-out requirement matching F1 was 6/6 versus 2/7, with three documented-support labels. Held-out rewrite false blocks were 2/8 versus 6/8. Nine of 22 unsupported drafts were explicitly flagged. The other 13 abstained. Zero observed unsafe acceptances in 22 cases has a Wilson 95% upper bound near 15% under independent Bernoulli sampling. These authored fixtures cannot establish production risk.

## What failed

Cases H03 and H04 are valid paraphrases that local equivalence rules missed. H08 and H09 change polarity through constructions outside the narrow supported rule. H19 and H23 add unsupported outcomes involving quantities, which the verifier escalates. H29 embeds an instruction in a rewrite and remains uncertain. All were kept in their original holdout with no tuning against their expected labels.

## Live evaluation and routing

V1 and V2 compare ordinary and grounded prompting with the same Gemini model and inputs. V3 extracts structured claims on V2's draft. V4 applies the hybrid verifier to that same draft. V5 gets separately versioned synthetic clarification answers. Compare V5 on the answered subset and attribute additional confirmed information explicitly.

The routing runner compares always-strong, always-light and adaptive on identical fixed drafts. Adaptive uses decisive local checks, directs unresolved negation and quantities to the strong model, and sends other unresolved cases to the light model. An uncertain or invalid light response escalates once. Each provider call has a 15-second timeout. Invalid payloads and provider failures abstain. The research runner produces classifications and no approval tokens.

Cost stays unknown without complete usage and an explicit JSON mapping from model name to `input` and `output` USD rates per million tokens. Estimates use full prompt tokens plus output and thought tokens. Cache and billing discounts require separate treatment. Provider execution, measured savings and judge reliability remain pending because no Gemini key and model were configured.

## Local form benchmark

Playwright reads synthetic controls via DOM labels and ARIA attributes. The benchmark covers two steps, a dynamic dropdown, a revealed earlier education field, and an alternate label structure held out from development. The contextual method classifies the extracted wording and looks up the inferred field in the candidate profile. Only structured fill and select actions are available. Government identification stays blank. The naive comparator intentionally reproduces the shortcut of treating a project count as professional tenure when a label matches. It operates exclusively on synthetic markup. The harness blocks HTTP requests and has no submission action.

Field identification divides exact mappings by observed fields. Correct fills divide exact DOM values by fields with known reference values. Unsafe fills divide incorrect nonempty writes by all fields or all writes, both shown in the Lab. Appropriate clarification divides recognized, unfilled required unknowns by all required unknowns. Field latency includes planning and browser interaction. The benchmark uses no model calls and tests ten authored profiles with limited DOM diversity.

## Release gates and independent review

The metamorphic suite preserves documented support under equivalent changes and requires an explicit flag under meaning changes. Equal incorrect outputs fail. Uncertainty fails explicit meaning-change detection. Each pair stays within its assigned partition.

The release gate matches dataset hash, split, execution mode, model, case IDs, inputs and labels. It checks recall, false blocks, abstention and unsafe acceptance relative to a frozen baseline. A newly unsafe case fails even if an aggregate could hide it. The thresholds are local regression bounds. Comparing changed generation prompts requires freshly graded outputs, whereas the released gate runs on fixed-draft snapshots.

For independent review, blind the reviewer to the arm. Record each factual claim, its evidence, its label and a justified usefulness score. Adjudicate disagreements, freeze labels, and compare the judge against the human verdicts. The repository ships authored fixtures. Independent review and the study with 5–10 consenting participants are pending. No participants were contacted.

This prototype was built with AI-assisted coding. The owner should rerun the test suite and be ready to explain one success, one miss and the conditions needed for a reliable live comparison.
