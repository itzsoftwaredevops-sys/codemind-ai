# CODEMIND AI — Final Year Project Research Findings Dossier

- **Project Title:** Design, Implementation and Evaluation of an AI-Assisted Software Engineering Copilot for Legacy Codebase Comprehension, Architecture Recovery and Modernization.
- **Author:** Abdulganiyyu Mustapha Muhammad · **Programme:** B.Sc. Software Engineering · **Institution:** Federal University Dutse, Nigeria
- **Frozen System Reference:** `main` @ `28a4fbb73c57deec3553fb0d751d58ea400a51ff` (Tree `657ce6c30e5b93455829f4b88bd4374874571be7`; external baseline `codemind-research-baseline-b4-2027` digest `d2a56ced...`)
- **Strict Honesty Notice:** No fabricated citations, DOIs, human ratings, or developer productivity claims appear in this dossier.

---

1. **Research Problem:** Onboarding onto and modernizing unfamiliar legacy multi-language repositories is slow and error-prone when developers rely solely on ad hoc search; conversely, sending private source code to external LLMs creates privacy risks and unsupported hallucinations.
2. **Identified Research Gap:** Existing code-intelligence workflows rarely combine (a) deterministic static facts (AST, imports, cycles, routes, DB FKs) with (b) privacy-preserving local retrieval, explicit abstention on missing evidence, and reproducible separation of measured facts vs heuristics vs AI inference.
3. **Project Objectives:** (1) Ingest and analyze JS/TS/Python repositories safely without executing target code; (2) recover architecture, dependencies, APIs, DB schemas, and quality metrics; (3) provide evidence-grounded `LOCAL_EXTRACTIVE` Q&A with explicit abstention and optional opt-in LLM adapters; (4) generate refactoring/test-gap/report artifacts; (5) evaluate rigorously with reproducible benchmarks and prepare human comprehension studies.
4. **Research Questions (RQ1–RQ7):** Architecture extraction (`RQ1`), dependency/API/DB extraction (`RQ2`), retrieval ranking (`RQ3`), citation/claim support (`RQ4`), recommendation grounding (`RQ5`), analysis runtime scaling (`RQ6`), and abstention consistency under missing/false-premise evidence (`RQ7`).
5. **Proposed Architecture:** Modular monolith (`apps/api` FastAPI, `apps/worker` Celery, `apps/web` Next.js 15, `packages/language-adapters`, `packages/analysis-core`, `packages/ai-core`) with PostgreSQL + `pgvector` & Redis in Linux/CI and SQLite/inline fallback locally. See [`CODEMIND_ARCHITECTURE.md`](../../CODEMIND_ARCHITECTURE.md).
6. **Software Engineering Methodology:** Incremental milestone development (Phases 0–11B.10) with strict CI gates (`ruff`, `mypy`, `pytest`, `tsc`, ESLint, Next.js build, Playwright Chromium E2E, Docker worker `Semgrep`/`OSV-Scanner`), versioned dataset registries (`v1`–`v5`), code-freeze evaluation, and immutable SHA-256 evidence bundles.
7. **Evaluation Methodology:** Pre-registered splits separating `DEVELOPMENT`, `VALIDATION`, consumed diagnostics (`11B.6`, `11B.7`, `S8`), untouched synthetic `S9` (`8` repos, `80` prompts), and real-world verified-MIT legacy repos (`5` repos, `22` prompts). Zero composite scoring; explicit undefined denominators.
8. **Dataset Provenance:** `DATASET_REGISTRY` `v1`–`v5` preserved untouched; `S9` (`zero_file_sha256_overlap_verified = true`, `8` template phrasing overlaps disclosed); `5` real-world MIT repos pinned at exact commit SHAs with independent ground truth (`real_world_ground_truth.json`).
9. **Comparative `B0`–`B4` Experiments (`S9`, `80` Prompts — [`untouched_s9_comparative_results.json`](./evidence/stage-11b9-2027-01-01/untouched_s9_comparative_results.json)):** `B0` Abst. F1 `0.2162` (`286` cites, `23` red.) -> `B1` `0.5661` (`128`, `14`) -> `B2` `0.5818` (`84`, `0`) -> `B3` lexical `0.5661` (`112`, `13`) -> **`B4` `0.8889`** (`90` cites, `0` red., `FP=13/16`, `Dec=3/3`, `Meta=6/8`, `Cov=0.9184`).
10. **Engineering Improvements:** Express alias/nested router extraction (`KI-014`), canonical ecosystem taxonomy, duplication window consolidation (`KI-016`), repo-name metadata filtering & IDF eligibility gate (`B2`), entity-anchored false-premise detection, Python AST decorator & preamble chunking, and `REPO_METADATA` intent (`B4`).
11. **Static Extraction Results:** Synthetic `S9` micro `1.0000` F1 (`8/8` EM) across all `8` populated capabilities + clean security control `0/0/0`. Real-world MIT legacy repos (`5`): `5/5` sampled Flask routes, `2/2` sampled DB tables, `74/74` grounded refactoring paths, `5/5` Markdown reports (`Pipfile` gap disclosed on `flask-realworld`).
12. **Retrieval Results:** `S9` `B4` `MRR=0.9694`, `R@1=0.6844`, `90/90` structural citation validity, `0` redundancy. Real-world legacy repos: **`7/7` (`100%`)** non-metadata queries cited the independently annotated target file; `73/73` (`100%`) structural validity.
13. **Abstention Findings:** Dramatic synthetic gain (`B0` `0.2162` -> `B4` `0.8889`), **tempered honestly by real-world generalization drop (`F1=0.4615`, `P=1.0000`, `R=0.3000`, `TP=3, FP=0, FN=7, TN=12`)** caused by incidental generic verbs/nouns matching across `139`–`358` chunks (`6/7` missed cases still flagged `PARTIAL_EVIDENCE`).
14. **Latency Trade-Offs:** `S9` median `B4` `46.59 ms` (`p95 = 131.46 ms`) vs `B3` lexical `0.56 ms`; real-world static+report runtime `0.50 s`–`6.12 s` per repo (`28`–`152` files).
15. **Remaining Failure Cases:** `Pipfile` dependency manifest unsupported (`flask-realworld`); `B4` `==1` matched-concept rule bypassed by generic English words in large real-world codebases (`RW-ES-04`, etc.); metadata citation picker favors dotfiles/examples alphabetically (`RW-MB-03`, `RW-PK-02`); `S9` `FN=3` / `FP=4` minor edges.
16. **Threats to Validity:** Zero independent human raters (`inter_rater_agreement: N/A`); synthetic fixture size bias; `LOCAL_EXTRACTIVE`-only evaluation (`EXT-4` blocked); Windows host lacks native `Semgrep`/`OSV-Scanner` (`KI-005`, mitigated in Linux CI); `0` usability participants conducted.
17. **Ethical Considerations:** Zero target code executed; zero external code egress by default; third-party evaluation limited to verified MIT repos with zero offensive security testing/disclosure; full FUD 18-artifact ethics/consent/anonymization package prepared (**`PREPARED — NOT CONDUCTED`**).
18. **Future Research Opportunities:** Technical-proper-noun premise gating for large real-world repos; `Pipfile`/`poetry.lock` dependency parsing; metadata citation ranking (prefer app entrypoints over dotfiles); executing the prepared FUD usability study & blinded 2-rater semantic review; authorized evaluation of external generative LLMs (`EXT-4`).

## RQ-to-Evidence Mapping Matrix

| RQ | Question Focus | Status | Primary Reproducible Artifact |
| :---: | :--- | :---: | :--- |
| **RQ1** | Architecture extraction | **`COMPLETE`** | `stage-11b9-2027-01-01/static_regression_s9.json`, `real_world_evaluation_results.json` |
| **RQ2** | Dependency / API / DB extraction | **`PARTIAL`** | `static_regression_s9.json` (`1.0` F1), `real_world_evaluation_results.json` (`Pipfile` gap) |
| **RQ3** | Retrieval ranking | **`COMPLETE`** | `untouched_s9_comparative_results.json` (`MRR 0.9694`), real-world `7/7` target hits |
| **RQ4** | Citation & semantic claim support | **`AWAITING HUMAN EVALUATION`** | `untouched_s9_semantic_review_agent_assisted.json`; blinded kit ready (`human_review/`) |
| **RQ5** | Recommendation grounding & usefulness | **`AWAITING HUMAN EVALUATION`** | Structural `74/74` real-world grounded; human usefulness `PREPARED — NOT CONDUCTED` |
| **RQ6** | Runtime & resource scaling | **`COMPLETE`** | `stage-11b6-2027-01-01/` scale trials + real-world `0.5–6.1 s` runtimes |
| **RQ7** | Abstention & false-premise reliability | **`PARTIAL`** | `S9` `F1=0.8889`, real-world **`F1=0.4615`** (`R=0.3000`, `6/7` flagged `PARTIAL_EVIDENCE`) |
| **EXT** | External LLMs / SMTP / Cloud / Auth GH | **`BLOCKED`** | `docs/ux/FUNCTIONAL_MATRIX.md` (`EXT-1`, `EXT-2`, `EXT-3b`, `EXT-4`; `₦0` budget) |
