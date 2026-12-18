# EvidenceGuard interview guide

## V5 interview walkthrough

Start with the [Overview](http://127.0.0.1:8765/overview). Show the source, the rewritten responsibility and the approval boundary. In the [Failure Explorer](http://127.0.0.1:8765/lab#failures), choose frozen data, NLI and F17. Explain how attending a meeting became chairing it. Standalone NLI accepted it. The hybrid withheld approval but missed the explicit flag. Copy it into the sandbox and test a new sentence.

**Why use a local model?** It compares unfamiliar wording with evidence without a provider request. It can still misjudge responsibility, so support scores cannot sign an export.

**Did Gemini help?** In the frozen replay it flagged two additional unsupported claims, both with the wrong subtype. Exact accuracy stayed at 17/30. Seven 503s and two timeouts affected Gemini alone.

**Can this judge candidates?** No. It compares statements and identifies review questions. The labels are synthetic, the sample is small and the eligibility rules overlap with the grading logic. An independent blind review is still needed. [Methods and failure analysis](V5.md)


## Chapter 1 — The first impression

**What did you build?** EvidenceGuard reviews the evidence behind résumé claims and uses that evidence to rank synthetic candidates against a job. If two people mention AWS, a recruiter can see whether it appears in a skills list, in a project statement, or as something they are learning.

**Why build it?** Keyword overlap can surface the right vocabulary without telling a recruiter where it came from. EvidenceGuard makes that distinction visible with the source text and its location.

**What can you claim about your contribution?** Explain the problem, the choices you understand, and what you personally ran, reviewed, or changed. The Git history and project documents record engineering and experiment work. Describe any coding-assistant collaboration directly.

## Chapter 2 — Behind the scenes

A PDF or DOCX goes to `documents.py`. EvidenceGuard extracts text and reference maps. The local FastAPI server signs the map against the text, so editing the text invalidates stale document references. `evidenceguard.py` classifies lines, parses job requirements, and finds supporting or conflicting snippets. `recruitment.py` combines those results with BeyondMatch retrieval and returns the components and source quotes.

TF-IDF gives a word more influence when fewer résumés use it. An embedding encodes a sentence as a numeric vector. Cosine similarity compares vector direction. Hybrid retrieval averages the two signals when a local encoder is available. Gemini assists some optional verification cases and requires explicit opt-in. SQLite stores optional feedback. Ranking works without Gemini.

## Chapter 3 — The deep dive

- `server.py` validates inputs, keeps requests on the local app and exposes extraction, verification, ranking and sample roles.
- `evidenceguard.py` supplies `evidence_profile`, `match_requirement` and the conservative rewrite verifier.
- `beyondmatch/core/matching.py` computes document term weighting and supports local MiniLM when configured.
- `recruitment.py` runs the evidence matcher once per candidate-requirement pair and constructs traceable scores.
- `evaluate_recruitment.py` runs four controlled scenarios with explicit grades and reports NDCG and best-documented top-one counts.
- `tests/test_recruiter_integration.py` exercises uploaded DOCX references, ranking, unresolved evidence and rewrite validation.

Think through one score. With retrieval .40, evidence .80 and an evidence share of .65, the rank score is .35 × .40 + .65 × .80 = .66. NDCG rewards moving strongly relevant cases earlier. Test one component at a time. If lexical coverage differs from expectation, inspect tokenization. If a source is missing, inspect the recognized section and signed references before changing the ranking mix.

## Chapter 4 — The interview room

**How do you know evidence weighting helps?** On four authored cases, the optional ONNX ablation raised mean NDCG@3 from .567 for hybrid retrieval to .927 for the evidence-aware method. These cases were designed to expose documentation differences, so this is mechanism validation. Recruiter labels and a held-out comparison are the next evidence needed.

**Can a candidate fake a résumé?** Yes. Source-linked documentation helps a recruiter check what a résumé says. Independent references and credential checks are separate tasks.

**Why keep uncertain candidates?** Missing or ambiguous information calls for clarification. A shortlist score should help reviewers inspect the case rather than make the hiring decision.

**What would you test at scale?** Recruiter agreement, rank stability across layout changes, latency with realistic volumes, and whether free text or stated requirements introduce unfair proxies.

**What should I demo?** Load the recruiter sample, compare TF-IDF with evidence-aware ranking and open AWS evidence for each profile. In Candidate Studio, verify a rewrite that adds an unsupported tool. Finish with the Lab and explain which outcomes came from controlled cases.

**Did the adaptive questions help?** In the 60-role Candidate Studio replay, asking all three questions was just as efficient as adapting their order. The earlier 91-profile experiment saved about 0.055 questions on average and slightly reduced exact top-five agreement. I would measure effort and satisfaction in a participant study before claiming a benefit.

**Why keep code out of the résumé score?** A reviewer can inspect a FastAPI route and the matching source lines. I cannot tell who wrote it or whether it runs from that snippet. The graph shows the signal without changing what the résumé actually documents.

**How do I show equivalence?** Load the recruiter example. Candidate B reports Information Technology. Compare the original Computer Science requirement with the alternative, then remove the alternative and rerun. The scenario changes while technical scores and open questions stay the same.

**Why did you keep the default weighting?** Several weight pairs tied on development data. Giving mentions more credit improved one synthetic variant’s technical score but lowered eligible relevance on reserved roles. I kept the default and published the trade-off. The results depend on how the résumés were generated.

**What went wrong when you scaled up?** Many profiles listed tools outside their project descriptions. The first evaluation also rewarded arbitrary ID order when scores tied. Averaging tied gains and testing a separate, explicitly synthetic project variant made both weaknesses visible. I would next ask independent reviewers to grade real, consented examples.

**Can you trust a zero-miss verifier?** I can only claim that result for previously inspected regression cases. On the additional challenges, two unsupported drafts still needed human review. I would show those cases during an interview. See [the full validation report](VALIDATION.md).

**Why did eligibility improve so much?** The benchmark computes eligibility from explicit constraints. Sorting known conflicts last uses overlapping information, so a large improvement is expected. The 0.909 result is diagnostic. I would need independent judgments to establish practical value.

**Did MiniLM beat TF-IDF?** Raw contextual MiniLM reached only 0.099 against 0.300 for TF-IDF on technical relevance. Tool lists and descriptions of other people’s work confused the encoder. Rules and evidence helped on these synthetic cases. I would test novel phrasing before claiming generalization.

**Why leave the classifier offline?** Its ordering was promising but it missed 390 of 700 positives at a 0.5 threshold. Ranking and classification answer different questions. See [component measurements](CONTEXT_REVIEW.md).
