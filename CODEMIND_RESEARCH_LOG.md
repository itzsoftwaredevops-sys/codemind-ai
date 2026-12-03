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
