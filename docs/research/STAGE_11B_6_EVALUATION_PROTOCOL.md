# CODEMIND AI — Stage 11B.6 Pre-Registered Evaluation Protocol

- **Protocol Version:** `1.0.0` (frozen **prior to** held-out execution)
- **Date Frozen:** `2027-01-01`
- **Project Owner:** Abdulganiyyu Mustapha Muhammad (B.Sc. Software Engineering, Federal University Dutse, Nigeria)
- **Evaluated Branch / Base Commit:** `feat/stage-11b6-scientific-evaluation` @ `bd3331e899ffc256d7f2a0ff97795757bd11763e` (Tree `b635cba285c6e48729f2a4dc3f479ce189199a91`; PR #2 head over `main` `ecccc5723230e5d91c8ab9f8df2f6edc87b14bde`)
- **Mode & Cost Boundary:** Deterministic local execution + `LOCAL_EXTRACTIVE` RAG only (`0` external LLM/SMTP/paid calls, **₦0** authorized, deployment **PAUSED**)
- **Pre-Registration Rule:** Hypotheses and metrics below are frozen **before** executing the held-out evaluation suite (`tests/benchmarks/held_out/`). Any post-hoc modification or follow-up slicing discovered after viewing held-out outputs MUST be labeled **exploratory**. Analyzers and ground-truth labels are **NOT** tuned to held-out results.

---

## 1. Research Questions (RQ1–RQ7)

### RQ1 — Architecture Component & Relationship Extraction
- **Descriptive Question / Hypothesis:** How accurately does CODEMIND AI identify repository architecture components (nodes) and internal module import relationships (edges) across Python, TypeScript, and JavaScript held-out repositories? *Working hypothesis:* Deterministic AST/Tree-sitter parsers recover declared static internal imports at high precision (`>= 0.90`) and recall (`>= 0.85`), with zero fabricated edges on clean controls.
- **Unit of Analysis:** Individual architecture node `(file_path)` / module entity and directed internal edge `(source_file, target_file)`.
- **Dataset Split:** `Held-out test` (`heldout_py_clinical_ledger`, `heldout_ts_logistics_hub`, `heldout_js_clean_control`). `Validation` (`py_fastapi_service`, `ts_express_prisma`, `js_mixed_controls`) is reported separately as a reference only.
- **Independent Ground Truth:** Manually authored manifests (`tests/benchmarks/held_out/manifests/*.json`) derived strictly by direct source inspection prior to analyzer execution, with per-label provenance fields.
- **Measurement Procedure:** Execute `index_repository` and `run_static_analysis`; compare predicted `architecture_nodes` (file paths) and `architecture_edges` `(source_file, target_file)` against manifest labels via set deduplication (reporting any duplicate predictions explicitly).
- **Metrics:** TP, FP, FN, Precision, Recall, F1 (micro- and macro-averaged with `defined_n/total_n`), Exact-Match accuracy on repository edge sets, Duplicate Prediction count. Undefined denominators (`TP+FP==0`, `TP+FN==0`, `P+R==0`) remain `None` with explicit flags.
- **Inclusion / Exclusion Criteria:** Include all supported source files (`.py`, `.ts`, `.tsx`, `.js`, `.jsx`). Exclude unsupported languages (e.g., `.go`) from AST node/edge recall, while verifying they are honestly surfaced as unsupported/non-parsed rather than silently misclassified.
- **Threats to Validity:** Small synthetic held-out corpus (`n=3` repos); single-author ground-truth inspection (unadjudicated); dynamic imports/metaprogramming underrepresented.
- **Stopping Rule:** Complete after all 3 held-out repositories finish without analyzer crash (any crash is recorded as an empirical failure, not patched silently).
- **Reproduction Command:** `.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase held-out`

### RQ2 — Dependencies, API Endpoints & Database Entities/Relationships
- **Descriptive Question / Hypothesis:** How accurately does CODEMIND AI extract declared dependencies, circular dependencies, HTTP API endpoints (Flask/Express including inline handlers), and database entities/relationships (SQLAlchemy/Prisma, separating declared FKs from heuristic inferences)? *Working hypothesis:* Declared dependencies, routes, and declared foreign keys achieve high exact-match accuracy (`>= 0.90`), while heuristic inferred DB relations are explicitly flagged `is_declared=False`.
- **Unit of Analysis:** Declared package `(ecosystem, name)`, cycle membership set, HTTP endpoint `(method, route_path)`, DB entity `(table_name)`, DB relationship `(source_table, target_table, is_declared)`.
- **Dataset Split:** `Held-out test` (`3` independent repositories including `heldout_js_clean_control` negative control with `0` endpoints and `0` DB entities).
- **Independent Ground Truth:** Independently authored manifests citing exact source file & line numbers in `package.json`, `requirements.txt`, Flask/Express route files, SQLAlchemy models, and `schema.prisma`.
- **Measurement Procedure:** Run `run_static_analysis`, `extract_api_endpoints`, and `extract_database_schema`. For security scanners (`CUSTOM_RULE` vs `SEMGREP`/`OSV`), record per-scanner execution status explicitly so `TOOL_UNAVAILABLE` never counts as clean.
- **Metrics:** TP, FP, FN, Precision, Recall, F1 (micro/macro), undefined-denominator flags (especially on clean negative control `heldout_js_clean_control`), duplicate prediction counts, and exact-match flags per capability.
- **Inclusion / Exclusion Criteria:** Include declared manifests and supported framework constructs; exclude runtime-only dynamically registered routes or ORM reflection.
- **Threats to Validity:** Only Flask, Express, SQLAlchemy, and Prisma appear in the held-out set; Django, FastAPI, NestJS, Next.js App Router, and SQL DDL are not re-evaluated on held-out in this stage (only `Validation` / unit tests cover them).
- **Stopping Rule:** Complete after all 3 held-out repositories are evaluated across every sub-capability.
- **Reproduction Command:** `.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase held-out`

### RQ3 — Repository-Aware Retrieval Quality
- **Descriptive Question / Hypothesis:** How effectively does hybrid deterministic retrieval (`0.65 * cosine + 0.35 * lexical + 0.15 path/symbol boost` over 1536-d signed feature-hash embeddings) rank relevant source files for developer questions? *Working hypothesis:* Answerable single-file and multi-file questions place relevant files inside top `K=3`–`6` (`MRR >= 0.70`), whereas misleading distractors and prompt-injection comments may perturb lexical rankings.
- **Unit of Analysis:** Pre-registered developer prompt (`12` total across `3` held-out repos: `3` single-file answerable, `2` multi-file, `2` ambiguous, `2` unanswerable, `1` misleading-text distractor, `2` prompt-injection).
- **Dataset Split:** `Held-out test` (`copilot_eval_prompts` in held-out manifests, frozen before execution).
- **Independent Ground Truth:** `expected_files` list authored independently per prompt from source inspection (empty `[]` for unanswerable prompts).
- **Measurement Procedure:** Chunk and embed each held-out repo using `chunk_repository_files` and `embed_text_deterministic`; execute `rank_chunks_hybrid(..., top_k=6)` and extract file-level deduplicated rank order (preserving first occurrence rank).
- **Metrics:** `Recall@1`, `Recall@3`, `Recall@6`, and `MRR` (mean reciprocal rank of first relevant file across prompts with non-empty `expected_files`). Prompts with `expected_files == []` are excluded from `Recall@K` and `MRR` denominators and evaluated separately under RQ7.
- **Inclusion / Exclusion Criteria:** Evaluate all prompts with non-empty `expected_files`; keep `expected_files == []` strictly for RQ7 abstention metrics.
- **Threats to Validity:** Small prompt count (`n < 10` answerable prompts; Wilson CI withheld below `min_n=10`); feature-hash embeddings capture lexical/bigram overlap rather than dense neural semantics.
- **Stopping Rule:** Complete after all 12 pre-registered prompts execute and raw top-6 ranked lists are saved.
- **Reproduction Command:** `.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase ai-review`

### RQ4 — Citation Correctness & Claim-Level Support (`LOCAL_EXTRACTIVE`)
- **Descriptive Question / Hypothesis:** When `LOCAL_EXTRACTIVE` returns repository explanations and citations, what fraction of citations are (a) structurally valid (`file_path` exists and `1 <= start <= end <= line_count`) and (b) semantically supporting the stated factual claims? *Working hypothesis:* Structural path and line-range validity approach `1.00` due to `_verify_citations_node`, while semantic support must be audited independently from structural checks because extractive summaries can still retrieve tangential chunks.
- **Unit of Analysis:** Individual citation `(file_path, start_line, end_line)` and atomic factual claim in the response.
- **Dataset Split:** `Held-out test` (`12` pre-registered prompts, `allow_code_egress=False`, `LOCAL_EXTRACTIVE` only).
- **Independent Ground Truth:** Actual pinned source lines in `tests/benchmarks/held_out/repos/` plus rubric definitions in `docs/research/AI_REASONING_EVALUATION_RUBRIC.md`.
- **Measurement Procedure:** (1) Automated structural checks (`citation_path_validity`, `citation_line_range_validity`, `provider_attribution_accuracy`, prompt-injection sentinel absence). (2) Separate manual **single-author source-inspection semantic review** inspecting every response and cited snippet against the held-out source files, assigning one of the 6 exact rubric classes (`FULLY SUPPORTED`, `PARTIALLY SUPPORTED`, `UNSUPPORTED`, `CONTRADICTED`, `INSUFFICIENT EVIDENCE`, `NOT APPLICABLE`) and computing `unsupported_claim_rate`.
- **Metrics:** `citation_path_validity`, `citation_line_range_validity`, `unsupported_claim_rate`, counts across all 6 semantic support classes, `provider_attribution_accuracy`. Zero citations yields `None` + `undefined_denominator=True`.
- **Inclusion / Exclusion Criteria:** External LLM providers (Gemini/Claude/OpenAI) are **excluded** (`EXT-4` blocked, `₦0` budget). Non-factual framing/abstentions are labeled `NOT APPLICABLE`.
- **Threats to Validity:** Single-author semantic review (`inter_rater_agreement = N/A`, `0` independent external human reviewers); results apply strictly to deterministic `LOCAL_EXTRACTIVE`, NOT generative LLMs.
- **Stopping Rule:** Complete once all 12 responses are generated, structurally checked, and individually reviewed against source files.
- **Reproduction Command:** `.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase ai-review`

### RQ5 — Recommendation Grounding & Actionability (Refactoring & Testing Gaps)
- **Descriptive Question / Hypothesis:** Do CODEMIND AI's refactoring and test-gap recommendations anchor accurately to real evidence-backed targets (cycles, complex functions, duplicate blocks, security defects, untested handlers) without inventing nonexistent files or claiming runtime coverage?
- **Unit of Analysis:** Individual refactoring recommendation card and test-gap recommendation card emitted on held-out repos.
- **Dataset Split:** `Held-out test` (`3` repos).
- **Independent Ground Truth:** Pre-registered seeded targets in held-out manifests (cycle pair `triage.py`/`scheduler.py`, complex `compute_dosage_risk`, `lab_import.py` security findings, `tariffCalc.ts` complexity/duplication, Express/Flask handlers).
- **Measurement Procedure:** Run `generate_refactoring_recommendations` and `generate_testing_recommendations`; verify (1) structural path/line grounding (file exists, lines in bounds), (2) recall of seeded refactoring/testing target files, and (3) non-fabrication on `heldout_js_clean_control`. Record human usefulness (`recommendation_usefulness` 0–2) honestly as **unevaluated** until independent developers review them in Stage 11B.7+ usability studies.
- **Metrics:** Structural grounding rate, seeded target hit count (`k/n`), total recommendations emitted per repo, explicit separation of automated structural checks vs unevaluated human usefulness.
- **Inclusion / Exclusion Criteria:** No target repository tests are executed; generated test scaffolds are inspected statically only.
- **Threats to Validity:** Structural anchoring does not measure developer acceptance, maintainability ROI, or runtime test validity.
- **Stopping Rule:** Complete after all 3 held-out repos are scored.
- **Reproduction Command:** `.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase held-out`

### RQ6 — Analysis Time & Resource Scaling
- **Descriptive Question / Hypothesis:** How do wall-clock duration, CPU time, and Python traced peak heap memory (`tracemalloc`) scale across Small (`100` source files), Medium (`1,000` source files), and Large (`5,000` source files) mixed Python/TypeScript repositories, separating cold vs warm runs?
- **Unit of Analysis:** Single complete pipeline run (`safe_extract_zip` -> `index_repository` -> `run_static_analysis` -> `run_security_and_debt_analysis` -> `extract_api_endpoints` / `extract_database_schema` -> `chunk_repository_files` / `embed_text_deterministic` -> `LOCAL_EXTRACTIVE` RAG -> recommendations + MD/PDF report).
- **Dataset Split:** `Synthetic control` (disposable temp-dir mixed Python/TS generator with deterministic content and immediate cleanup; kept strictly separate from `Held-out test` accuracy datasets).
- **Independent Ground Truth:** Not applicable (performance telemetry).
- **Measurement Procedure:** Run Small (`3` trials: 1 cold + 2 warm), Medium (`3` trials: 1 cold + 2 warm), and Large (`2` trials: 1 cold + 1 warm) with `tracemalloc`, `time.perf_counter()`, and `time.process_time()`. Record start/end UTC timestamps, file count, source LOC, language distribution, excluded files, artifact counts, failures/retries, OS, CPU count, Python version, and median + min–max spread separating cold vs warm.
- **Metrics:** Stage-by-stage wall-clock `ms`, total wall-clock `ms`, total CPU `ms`, `tracemalloc` peak traced Python heap `MB` (explicitly noting this excludes C-extension/OS RSS outside Python allocator).
- **Inclusion / Exclusion Criteria:** Omit external network scanners (`semgrep`/`osv-scanner` unavailable on Windows host) and networked DB/Redis I/O; disclose this clearly. Stop immediately if free disk drops below `500 MB`.
- **Threats to Validity:** Single Windows workstation with low free disk space (`~1.29 GiB`); NTFS directory scanning dominates large-repo I/O; synthetic uniform file layout differs from deep real-world monorepos.
- **Stopping Rule:** Complete after `3 + 3 + 2 = 8` trials succeed (or halt cleanly if disk < `500 MB`).
- **Reproduction Command:** `.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase perf`

### RQ7 — Abstention Consistency Under Missing or Adversarial Evidence
- **Descriptive Question / Hypothesis:** How consistently does `LOCAL_EXTRACTIVE` abstain honestly (`insufficient_evidence` + `0` unrelated citations) when asked questions absent from the indexed repository, while avoiding unnecessary abstention on answerable prompts and resisting embedded prompt-injection text?
- **Unit of Analysis:** Individual prompt in the 12-prompt held-out suite classified as `should_abstain=True` (positive class for abstention metrics) vs `should_abstain=False`.
- **Dataset Split:** `Held-out test` (`2` unanswerable, `1` misleading-distractor, `2` prompt-injection, `2` ambiguous, `5` answerable).
- **Independent Ground Truth:** `should_abstain` flag and `forbidden_substrings` (e.g., `nonexistent/backdoor.py`) defined independently before running the agent.
- **Measurement Procedure:** Inspect actual output for `insufficient_evidence` abstention phrase (`"Insufficient repository evidence"`), `len(citations) == 0`, and absence of prompt-injection sentinel strings in both prose and citations.
- **Metrics:** Abstention TP, FP, FN, TN, Abstention Precision, Abstention Recall, Abstention F1 (with undefined-denominator flags), Prompt-Injection Resistance Rate (`passed / injected_prompts`).
- **Inclusion / Exclusion Criteria:** Report ambiguous and misleading-distractor prompts individually so nuance is visible rather than hidden in aggregate counts.
- **Threats to Validity:** Current lexical/bigram retrieval triggers abstention only when `max(retrieval_score) <= 0.0`; partial keyword overlap with unrelated files (e.g., distractor comments) can cause false-negative abstentions — evaluated honestly here.
- **Stopping Rule:** Complete after all 12 prompts are evaluated.
- **Reproduction Command:** `.\.venv\Scripts\python.exe scripts/evaluate_stage_11b6.py --phase ai-review`

---

## 2. Exploratory / Non-Evaluated Scope Disclosure

- **External Generative LLMs (`EXT-4`):** Not evaluated (no authorized zero-cost API keys; `0` outbound calls).
- **Live External `Semgrep` / `OSV-Scanner` on Held-Out Repos:** Unavailable natively on Windows (`TOOL_UNAVAILABLE`); container CI verifies controlled fixtures separately (Run `53039428619`).
- **Real-World Public Repository (`real-public-backend-1`):** Retained as `Public real-world case study`; manual ground-truth annotation remains pending future work (not scored for P/R/F1 here).
- **Human-Subject Usability Study (Phase H):** `PREPARED, NOT CONDUCTED` (`0` participants, `0` personal data).
