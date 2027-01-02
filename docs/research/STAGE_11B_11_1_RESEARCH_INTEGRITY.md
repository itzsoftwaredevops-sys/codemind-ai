# Stage 11B.11.1 — Research Integrity & Supervisor-Facing Summary (Phase J)

- **Date:** `2027-01-02`
- **Owner:** Abdulganiyyu Mustapha Muhammad · **Programme:** B.Sc. Software Engineering · **Institution:** Federal University Dutse (FUD), Nigeria
- **Budget:** `₦0` · **External Generative AI Calls:** `0` · **Participant Recruitment:** `0` (`NOT AUTHORIZED`)

## 1. Terminology Reconciliation Across Stages 11B.6–11B.11.1

| Term | Earlier / Ambiguous Usage | Standardized Stage 11B.11.1 Meaning |
|---|---|---|
| **Structural citation validity** | Previously mixed into "claim support" proxy in S11 (`b5_claims_sup = b5_valid`) | Strictly whether `file_path` exists in the repo and `1 <= start_line <= end_line <= line_count` |
| **Expected-file citation match** | Previously labeled `relevant_citations` | Strictly whether a cited file appears in the pre-registered `expected_files` list (`CORE_SUPPORTING`) |
| **Citation relevance** | Single binary match | Four-way label: `CORE_SUPPORTING`, `SUPPORTING_CONTEXT`, `TANGENTIAL`, `UNRELATED` |
| **Semantic claim support** | Conflated with citation validity in S11 (`0/166` proxy) | Independent atomic factual claims (`FULLY_SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `UNVERIFIABLE`, `NOT_APPLICABLE`, `NOT_EVALUATED`) |
| **`DETERMINISTIC_CHECK`** | Sometimes conflated with "groundedness" | Automated programmatic verification of exact paths, bounds, quoted structural rows, or abstention state |
| **`AGENT_ASSISTED`** | Not uniformly tagged before S9 | Semantic assessment performed by an AI assistant — **never** equated with independent human evaluation |
| **Human semantic review** | Worksheets prepared but unpopulated | Strictly requires completed ratings by independent human reviewers (`0` raters currently) |
| **Consumed diagnostic split** | Previously evaluated as held-out in its originating stage | Any dataset subsequently inspected for bug fixing or rule tuning (`S10`, `S11`) — **never** re-reported as untouched confirmation |

## 2. FUD Usability Study Package Preservation

The Federal University Dutse developer comprehension study package (`docs/research/STAGE_11B_10_USABILITY_PROTOCOL.md`, `STAGE_11B_10_HUMAN_REVIEW_PACKAGE.md`, `STAGE_11B_10_STATISTICAL_ANALYSIS_PLAN.md`) remains preserved untouched. No participants have been recruited, contacted, or rated, and zero human ratings have been fabricated.

## 3. Supervisor-Facing Executive Summary

- **Research Problem:** Deterministic repository-intelligence tools and AI coding copilots frequently hallucinate absent integrations, misidentify library entry points, conflate dev/test toolchains with runtime dependencies, and report structural citation checks as if they proved semantic factual accuracy.
- **Objectives:** (1) Provide deterministic, zero-egress repository analysis with traceable evidence; (2) separate structural citation validity from atomic factual claim support; (3) accurately identify Python library entry points and PEP 735 dependency groups without executing untrusted target code; and (4) measure real-world generalization and latency honestly.
- **Methods:** Progressive, versioned dataset registries (`v1`–`v7`) with strict split isolation; read-only static parsing (`tomllib`, `configparser`, `ast.parse` literal extraction, tree-sitter); frozen configuration manifests (`B4`, `B5`, `B5.2`); pre-registered unique-prompt evaluation (`5` brand-new permissive repos, `50` unique prompts, `0` overlap); and explicit separation of deterministic checks, `AGENT_ASSISTED` notes, and blank human-review worksheets.
- **Key Findings:**
  - Caught and retracted Stage 11B.11's proxy-metric flaw (`0/166` is structural validity, not semantic entailment; corrected S11 semantic status is `NOT_EVALUATED`).
  - On the fresh 5-repo / 50-unique-prompt evaluation (`UNTOUCHED_REAL_WORLD_S11_1`), frozen `B5.2` achieved: abstention `P=0.8824, R=1.0000, F1=0.9375` (`TP=15, FP=2, FN=0, TN=23`), `100%` structural citation validity (`87/87`, `49/87` expected-file match), `Top-1 = 5/5` entry-point accuracy, `8/8` runtime npm deps (`F1=1.00`), `21/22` PEP 735 group entries (`P=1.00, R=0.9545`, `0` production promotions), and **`4.76x` faster warm median latency (`37.38 ms` vs `177.82 ms`)** / **`14.31x` lower p95 (`86.67 ms` vs `1240.18 ms`)** than `B5.1`.
- **Key Limitations:** Small fresh sample (`n=5` repos, `50` prompts); `2` entrypoint phrasing over-abstentions (`ms-04`, `cp-04`); `1` cross-group PEP 735 dedup omission (`markupsafe` `typing:pytest`); `4/5` conservative abstentions on compound partial queries; `0` human semantic raters; `0` user study participants; `0` live generative LLM calls.
- **Proposed Next Phase (Owner-Gated):** Execute the ethics-approved FUD developer comprehension study (`n >= 12`–`20` target), populate blinded claim-review worksheets with `>= 2` independent human raters, and run owner-authorized live zero-cost/funded LLM comparison against `LOCAL_EXTRACTIVE`.
