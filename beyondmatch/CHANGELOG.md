# BeyondMatch changelog

## v0.3.0 · 13 December 2026

- Expanded the evaluation catalog to 300 synthetic candidates and 60 jobs and separated technical from eligible-candidate relevance.
- Ran all seven retrieval pipelines with the official MiniLM encoder through CPU ONNX Runtime. Added reproducible results and setup instructions.
- Added a blinded 960-pair review packet. The supplied judgments are provisional pending independent review.
- Strengthened EvidenceGraph checks for misleading imports, aliases, stubs, unreachable code and unsupported claims.
- Compared adaptive and fixed onboarding on 91 held-out synthetic profiles.
- Added dedicated Python 3.12 GitHub Actions checks for BeyondMatch.

See the [local improvements report](docs/local_improvements.md) for the benchmark, methodology and limitations.
