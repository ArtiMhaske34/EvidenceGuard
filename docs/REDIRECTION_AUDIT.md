# Redirection audit

The app already accepted a résumé and a job, extracted source evidence, classified limited eligibility, collected missing-skill clarifications, checked selected rewrites, and saved optional feedback. Those flows were verified previously and are retained as candidate-facing research demonstrations.

Résumé tailoring and skills analysis overlap with publicly advertised Rezifi functionality. The demo now uses them to illustrate evidence and review decisions. It does not provide job discovery, submission, a full résumé editor, or an application tracker. The lightweight frontend, Python API, local database, provider adapter and evaluation tooling remain appropriate for a reproducible prototype. [Rezifi features](https://rezifi.com/features)

The previous comparison had 60 real fixed-draft outputs and explicitly labelled its illustrative or unmeasured claims. The audit found no invented evaluation scores in application code. It did find a narrow experiment, no way to inspect a paired comparison in the browser, and a real case where a skill in an unrelated instruction was treated as demonstrated. The new lab reports paired deterministic arms, staff-review states and real case text. The skill demonstration guard now checks the matching sentence.

The screen redesign replaces the simultaneous large form with a compact document flow, progressive evidence and clarification, and an adaptive original-versus-draft view. A candidate can restore a draft without changing source material.

Live Gemini experiments and participant research are pending. Secondary hiring guidance remains a follow-up research question. PDF and DOCX findings apply to one synthetic résumé rendered seven ways, and label independence is a prerequisite for stronger external claims.
