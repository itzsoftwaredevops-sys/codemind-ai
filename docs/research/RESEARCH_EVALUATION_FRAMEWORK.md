# Research Evaluation Framework — CODEMIND AI

- **Programme:** B.Sc. Software Engineering Final Year Project · **Institution:** Federal University Dutse, Nigeria
- **Owner:** Abdulganiyyu Mustapha Muhammad · **Baseline Commit:** `ecccc5723230e5d91c8ab9f8df2f6edc87b14bde`
- **Status:** Stage 11B.6 Pre-Registered Local Scientific Evaluation Executed ([`STAGE_11B_6_EVALUATION_PROTOCOL.md`](./STAGE_11B_6_EVALUATION_PROTOCOL.md), [`DATASET_REGISTRY_V2.json`](./DATASET_REGISTRY_V2.json), [`STAGE_11B_6_RESULTS.md`](./STAGE_11B_6_RESULTS.md)); Human Usability Study `PREPARED, NOT CONDUCTED`

> **Academic Integrity Policy:** No synthetic survey scores, fabricated participants, unverified literature references, or invented benchmark numbers are recorded in this document. Every metric reported by CODEMIND AI must originate from reproducible script execution with recorded commit SHA, hardware/software specs, and raw JSON output.

## 1. Evaluation Dimensions (12 Dimensions)

| # | Dimension | Research Question | Primary Method | Automated / Human | Current Status |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 1 | Architecture extraction accuracy | RQ1 | Labeled fixture edge-set Precision / Recall / F1 | Automated | Preliminary fixtures verified (`run_benchmarks.py`) |
| 2 | Dependency extraction precision & recall | RQ1 | Internal import graph vs independent ground truth | Automated | Preliminary fixtures verified |
| 3 | API endpoint extraction accuracy | RQ1 | FastAPI/Flask/Django/Express/NestJS/Next.js routes | Automated | Preliminary fixtures verified |
| 4 | Database relationship extraction accuracy | RQ1 | Declared FK vs heuristic inferred separation | Automated | Preliminary fixtures verified |
| 5 | Recommendation relevance | RQ4 | Structured rubric on refactoring & testing cards | Human + Automated | Rubric prepared for Stage 11B.6 |
| 6 | Citation correctness | RQ3 | Exact file existence + line-range bounds + claim support | Automated (bounds) + Human (entailment) | Bounds verified; human entailment pending |
| 7 | Unsupported claim rate | RQ3 | Claim-level fact check against source snippets | Human audit protocol | Metric formula implemented (`run_research_evaluation.py`) |
| 8 | Analysis execution time | Perf | Wall-clock per stage (`INGEST`..`REPORT`) | Automated | Measured (`PHASE10_PERFORMANCE_RESULTS.md`) |
| 9 | Resource consumption | Perf | Peak RSS memory & disk footprint per tier | Automated | Measured (`PHASE10_PERFORMANCE_RESULTS.md`) |
| 10 | Repository scalability | Perf | Small (100), Medium (1,000), Large (5,000) files | Automated | Measured (`PHASE10_PERFORMANCE_RESULTS.md`) |
| 11 | Usability | RQ4 | Task-completion & SUS rubric with consenting peers | Human study (IRB/dept approval) | Protocol only — **0 participants recruited yet** |
| 12 | Deterministic baseline comparison | RQ3/RQ4 | `LOCAL_EXTRACTIVE` vs external LLM (where authorized) | Automated + Human | Local baseline ready; live LLM pending `EXT-4` |

## 2. Controlled Experimental Protocol (For Stage 11B.6)

1. **Freeze System Under Test:** Record exact Git commit SHA, Python/Node/`pnpm` versions, OS, CPU/RAM, and scanner binary versions (`Semgrep`, `OSV-Scanner`).
2. **Separate Ground Truth from Output:** Ground-truth manifests live in `tests/benchmarks/manifests/` (or external versioned JSON) and are authored independently before executing the analyzer.
3. **Deterministic Static Evaluation:** Execute `scripts/run_research_evaluation.py` and `scripts/run_benchmarks.py` in isolated temp dirs.
4. **AI Grounding Evaluation (When Authorized):** Compare `LOCAL_EXTRACTIVE` baseline against each authorized external LLM provider using the exact same prompt set and retrieved chunks, scoring Citation Precision and Unsupported Claim Rate blindly where possible.
5. **Report Negative & Partial Results:** Report unsupported languages, `TOOL_UNAVAILABLE` scanner states, and `undefined_denominator` metrics verbatim rather than excluding them.

## 3. Threats to Validity

- **Construct validity:** Synthetic fixtures simplify real-world metaprogramming, dynamic imports, and monorepo path aliases.
- **Internal validity:** Deterministic rule-based extractors tuned on small fixtures can overfit unless evaluated on unseen held-out open-source repositories.
- **External validity:** Initial AST support covers **Python, JavaScript, and TypeScript** only; findings do not generalize to Java, Go, Rust, or C++ until dedicated adapters are implemented.
- **Reliability:** Live LLM outputs are non-deterministic unless temperature is pinned near zero (`0.1` in CODEMIND AI) and repeated runs are aggregated.
