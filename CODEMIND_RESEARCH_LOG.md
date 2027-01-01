# CODEMIND AI — Academic Research Log

**Proposed Research Title:**
*"Design and Implementation of an AI-Driven Software Repository Intelligence System for Automated Legacy Software Analysis, Architectural Understanding, and Modernization."*

**Classification:** B.Sc. Software Engineering Final Year Project

## Research Questions

- **RQ1:** How effectively can the platform extract architectural relationships from supported repositories?
- **RQ2:** How accurately can the analysis pipeline identify selected security and code-quality issues?
- **RQ3:** How effectively can repository-aware AI explain unfamiliar software systems?
- **RQ4:** How useful are the platform's engineering recommendations to developers?

## Log Entries

### [2026-12-02] Phase 0 — Research Methodology & Evidence Folder Initialized
- Established `docs/research/RESEARCH_METHODOLOGY.md` and `docs/research/evidence/` to store reproducible evaluation artifacts, ground-truth fixture definitions, and benchmark scripts.
- Defined strict separation between **implementation evidence** (measured static analysis outputs, actual test runs) and **research evaluation claims** (to be measured in Phase 9 using precision, recall, F1, latency, and structured developer evaluation).

### [2026-12-03] Phase 9 — Empirical Benchmark Suite Executed (`scripts/run_benchmarks.py`)
- Executed reproducible evaluation against 3 labeled benchmark repositories (`py_fastapi_service`, `ts_express_prisma`, `js_mixed_controls`) on `Windows-11-10.0.22000-SP0`, Python `3.14.5`, git baseline `40e8744`.
- **RQ1 Measured Micro-Aggregate:** Internal Architecture Edges `F1=1.0000` (`6 TP, 0 FP, 0 FN`); API Endpoints `F1=1.0000` (`4 TP, 0 FP, 0 FN`); Database Relationships `F1=1.0000` (`3 TP, 0 FP, 0 FN`).
- **RQ2 Measured Micro-Aggregate (`CUSTOM_RULE` only; external `semgrep`/`osv-scanner` unavailable on Windows host):** `F1=1.0000` (`3 TP, 0 FP, 0 FN`) including negative control `shell=False` handling.
- **RQ3 Measured AI Grounding:** `14/14` verified file/line citations (`citation_validity_rate=1.0`), `3/3` injected hallucinated file paths stripped by `verify_citations`, and `100%` external egress suppression under opt-out (`allow_code_egress=False`).
- **Runtime Performance:** Total deterministic + embedding + recommendation + 13-section PDF pipeline runtime measured between `166.50 ms` (`ts_express_prisma`) and `333.44 ms` (`js_mixed_controls`).
- Full JSON evidence stored in [`docs/research/evidence/benchmark_results_phase9.json`](./docs/research/evidence/benchmark_results_phase9.json) and summarized in [`docs/research/PHASE9_EVALUATION_REPORT.md`](./docs/research/PHASE9_EVALUATION_REPORT.md).

### [2026-12-03] Phase 10 Workstreams 10.1–10.2 — Audit Disclosure & Scale Benchmark Targets
- **Independent Audit Completed ([`docs/audit/PHASE10_CODEBASE_AUDIT.md`](./docs/audit/PHASE10_CODEBASE_AUDIT.md)):** Explicitly reaffirmed that Phase 9 RQ1–RQ4 measurements reflect 3 small synthetic repos (`2`–`6` files each), native `CUSTOM_RULE` SAST only, SQLite inline execution, and mocked external LLM HTTP transports (`httpx.MockTransport`) alongside local extractive mode.
- **Planned Phase 10 Expansion (`Workstreams 10.4 & 10.8`):** Expand benchmark corpus to Small (`~100` source files), Medium (`~1,000` source files), and Large (`~5,000` source files) target repositories, evaluate real `semgrep` & `osv-scanner` detection on Linux/Docker against vulnerable and negative controls, and record live PostgreSQL/`pgvector`/Celery concurrency telemetry before `v1.0.0-rc.1`.
### [2026-12-03] Phase 10 Workstreams 10.7–10.8 — Security Hardening & Scale Performance Corpus
- **Security Assessment ([`docs/audit/PHASE10_SECURITY_ASSESSMENT.md`](./docs/audit/PHASE10_SECURITY_ASSESSMENT.md)):** Documented remediation of `P0-1..3` and `P1-3..5` controls with regression test coverage across `63` pytest tests and `3` Playwright real-browser end-to-end suites.
- **Scale & Concurrency Benchmarks ([`docs/research/evidence/PHASE10_PERFORMANCE_RESULTS.md`](./docs/research/evidence/PHASE10_PERFORMANCE_RESULTS.md)):** Generated and profiled Small (`102` total files), Medium (`1,002` total files), and Large (`5,002` total files) synthetic mixed Python/TypeScript repositories (`scripts/run_scale_benchmarks.py`):
  - Following measurement of Windows `index_repository` double-open overhead (`55.2 s` initial), refactored [`indexer.py`](./packages/analysis-core/src/analysis_core/ingestion/indexer.py) to `os.scandir` + single-pass `_inspect_file` I/O.
  - Post-optimization measured wall times: **Small** `1,402.6 ms` (`6.32 MB` traced peak memory), **Medium** `14,744.58 ms` (`53.89 MB`), **Large** `85,633.56 ms` (`83.08 MB`, of which AST/Tree-sitter static + graph parsing across `5,000` files took `5,903.54 ms`, security/debt `2,328.91 ms`, API/DB intel `3,362.75 ms`, chunk/embed `5,159.73 ms`, local RAG `1,203.44 ms`, report/PDF `538.45 ms`, while Windows NTFS single-directory metadata/`index` accounted for `60.35 s`).
  - Concurrent `4 x 100`-file parallel execution (`ThreadPoolExecutor`) completed in `4,284.74 ms` wall time.
- **Public Sample Provenance & UI Lab Performance (2026-12-30, `feat/codemind-ui-functional-parity`):**
  - Added reproducible, redistributable TypeScript fixture (`tests/fixtures/public_sample_repo/`, `5` files, `4` parsed modules, `3` AST edges, `2` Express endpoints, `pricing.ts` fan-in `2`, `calculateOrderTotal` CC `8`) verified against fresh analyzer execution by `tests/unit/test_public_sample_provenance.py`.
  - Fixed Express inline callback `handler_name` extraction bug (`api_extractor.py` previously parsed `(req, res)` as handler `"res"`; now emits `"<inline>"`).
  - Lab-only local production-build measurements (`next start`, `1440×900` Chromium, synthetic FastAPI fixture): `LCP = 796 ms`, `CLS = 0`, `jsTransfer = 169,782 B` (`562,638 B` decoded), `openProjectMs = 981 ms` (baseline `1,934 ms`), `openArchitecturePickerMs = 798 ms` (baseline `4,737 ms`), `openArchitectureMs = 988 ms` (baseline `8,807 ms`). These are controlled local lab measurements, not real-user field telemetry (RUM).

### [2026-12-30] Stage 11B.2 — Reproducible Web Vitals Stabilization & Residual Defect Remediation
- Executed 5 cold-load desktop (`1440×900`) and 5 cold-load mobile (`390×844`) measurements with cache disabled (`scripts/benchmark_web_vitals.mjs`, Chrome `159.0.8154.113`, `next start` local loopback lab — see [`docs/research/evidence/STAGE_11B_2_PERFORMANCE.md`](./docs/research/evidence/STAGE_11B_2_PERFORMANCE.md)).
- Diagnosed font-swap line-wrap shifts (`CLS = 0.099`, `reducedMotionCls = 0.1125`) via `PerformanceObserver("layout-shift")` attribution, applied reserved hero heights + balanced 2-line headline + single-row 5-step bar (`lg:flex-nowrap`), and reduced **Desktop CLS** to **`0.0012`** (`-98.8%`), **Reduced-Motion CLS** to **`0.0012`** (`-98.9%`), **Mobile CLS** to **`0`**, **Desktop LCP median** to **`380 ms`** (`p75 412 ms`, `max 960 ms`), and **Mobile LCP median** to **`360 ms`** (`p75 404 ms`, `max 408 ms`), with `0` post-idle shifts/mutations.
- Reaffirmed academic validity boundary: these metrics represent controlled local loopback lab tests, distinct from real-user WAN/field telemetry (RUM), live Linux container benchmarks, or external cloud evaluation.

### [2026-12-31] Stage 11B.3 & 11B.3.1 — Live Linux CI Evidence & Complete Dependency Audit Accounting
- Fresh PR #1 Linux CI (`52916232372` / `52916232371` on synthetic merge `8e1595f`) verified `PostgreSQL 16 + pgvector`, `Redis 7`, Celery (`1 passed, 0 skipped` in `2.46s`), `Semgrep 1.190.0` (`1`/`0`), `OSV-Scanner 2.7.1` (`40`/`0`), and `CUSTOM_RULE` (`2`/`0`) with explicit `TOOL_UNAVAILABLE` handling (see [`docs/audit/STAGE_11B_3_CI_EVIDENCE.md`](./docs/audit/STAGE_11B_3_CI_EVIDENCE.md)).
- Achieved **100% non-editable Python dependency accounting (`108/108`)**: `107` via isolated `pip-audit 2.10.1` + `packaging==26.4` directly via `api.osv.dev/v1/query` (`{}` / `0` advisories), `1` editable workspace package explicitly excluded (`codemind-ai-core==0.1.0`), `0` unresolved packages.
- Documented `KI-013` risk dispositions (`orjson==3.13.0`: 4 CVEs, no upstream fix published; `pillow==13.0.0`: `CVE-2026-137940`, `13.1.0` not yet on PyPI) without premature risk acceptance (`docs/security/KI_013_RISK_DISPOSITION.md`).

### [2026-12-31] Stage 11B.4 & 11B.5 — Post-Merge `main` Baseline, Live Public GitHub Run & Evaluation Framework Prep
- PR #1 merged into `main` at `ecccc5723230e5d91c8ab9f8df2f6edc87b14bde` (post-merge CI Runs `52977891623` / `52977891620`, `5/5` green, `0` annotations); academic baseline `v1.0.0-rc.2` frozen outside Git (`KI-013` Option 1 recorded `2026-12-31`, expires `2027-01-30`).
- **Live Public GitHub Evaluation (`EXT-3a`):** Executed real unauthenticated read-only connector pipeline against `https://github.com/itzsoftwaredevops-sys/Backend-1` @ `36dbce05` (`171` files, `127` TS `Express`, `132` nodes, `204` edges, `1` `CUSTOM_RULE` finding, `SEMGREP`/`OSV`=`TOOL_UNAVAILABLE` on Windows, `64` debt items, `4` API endpoints, `3` DB entities, `1` declared FK, `438` `1536`-dim embeddings, `258.09s`).
- **Evaluation Framework Prepared (for Stage 11B.6):** Added [`RESEARCH_EVALUATION_FRAMEWORK.md`](./docs/research/RESEARCH_EVALUATION_FRAMEWORK.md), [`RESEARCH_DATASET_PLAN.md`](./docs/research/RESEARCH_DATASET_PLAN.md), [`RESEARCH_METRICS_SPECIFICATION.md`](./docs/research/RESEARCH_METRICS_SPECIFICATION.md), and [`scripts/run_research_evaluation.py`](./scripts/run_research_evaluation.py) with explicit undefined-denominator handling (`None` + `undefined_denominator=True`). Executed `--tier small` cleanly (`1.0` P/R/F1 on labeled manifests with `undefined_denominator=True` on empty negative controls, and `8/8` edges & `8/8` API routes on synthetic `small`). No human participants, survey scores, or live LLM claims fabricated.
- **Stage 11B.5.1 Research Readiness (`2026-12-31`):** Added 4-split [`DATASET_REGISTRY.json`](./docs/research/DATASET_REGISTRY.json) (`DEVELOPMENT`, `VALIDATION`, `HELD_OUT`, `REAL_WORLD_PUBLIC`, `random_seed: 20261231`), [`AI_REASONING_EVALUATION_RUBRIC.md`](./docs/research/AI_REASONING_EVALUATION_RUBRIC.md) (`10` dimensions, `6` support classes), blank [`CITATION_REVIEW_WORKSHEET.csv`](./docs/research/CITATION_REVIEW_WORKSHEET.csv), and [`GROUND_TRUTH_ANNOTATION_GUIDE.md`](./docs/research/GROUND_TRUTH_ANNOTATION_GUIDE.md), validated by automated schema & anti-leakage tests.
