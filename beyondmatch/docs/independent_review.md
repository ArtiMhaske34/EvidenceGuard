# Independent technical review

Use [blind_review.csv](../data/expanded/blind_review.csv). The packet contains 16 candidate–job pairs per job, 960 in all, sampled across positive and zero-grade provisional cases. The sample deliberately balances strata and does not estimate overall relevance prevalence. Machine ranks, provisional grades, pay, credentials and candidate preferences are omitted.

1. Give each reviewer a separate copy of the blank packet. Reviewers should work independently and avoid opening the provisional labels or benchmark results.
2. Have reviewers enter a stable reviewer ID, a grade and a brief reason. Use the candidate's stated past work and the job's technical responsibility. Tool mentions alone carry little weight.
3. Append the completed rows into one CSV with a single header. Leave unreviewed rows blank or omit them. Reviewers should preserve the candidate and job IDs.
4. Run the command below. A pair enters the reviewed benchmark when at least two distinct reviewers agree and no submitted reviewer disagrees. Disputed and unreviewed pairs remain unjudged. Record adjudication separately before running again.

| Grade | Technical rubric |
|---|---|
| 3 | Direct, hands-on work on the same technical outcome at credible scope |
| 2 | Direct smaller-scope work or substantial responsibility for part of the outcome |
| 1 | Some transferable hands-on work or limited supporting contribution |
| 0 | No useful technical evidence, including coordination only, tool-name mentions or course attendance alone |

```powershell
.\.venv\Scripts\python.exe -m core.run_benchmark --out reviewed-run --reviewed-csv combined-reviews.csv --require-semantic
```

On partial labels the ranking metrics condense the judged pairs before applying K. The report separately shows actual top-K judgment coverage, known violations, review flags and the number of jobs with usable positive labels. Treat rankings with low coverage conservatively.

Reviewer independence is a human process. Reviewer IDs and agreement establish provenance in the importer. No independent reviews were available for the delivered results.
