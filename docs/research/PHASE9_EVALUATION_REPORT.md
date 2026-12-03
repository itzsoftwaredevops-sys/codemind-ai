# Phase 9 Empirical Evaluation & Thesis Evidence Report — CODEMIND AI

**Recorded Execution Timestamp:** `2026-12-03T01:12:32Z`  
**Git Baseline Evaluated:** `40e8744`  
**Environment:** Windows 11 (`Windows-11-10.0.22000-SP0`), Python `3.14.5`, Node.js `v24.19.0`  
**Evidence JSON Artifact:** [`docs/research/evidence/benchmark_results_phase9.json`](./evidence/benchmark_results_phase9.json)  
**Reproducible Runner:** [`scripts/run_benchmarks.py`](../../scripts/run_benchmarks.py)

---

## 1. Benchmark Corpus Scope & Honesty Statement

The Phase 9 benchmark suite evaluates deterministic static extraction, custom-rule security analysis, RAG citation grounding, and execution latency across three labeled ground-truth benchmark repositories located in `tests/benchmarks/repos/`:

1. `py_fastapi_service` (Python + FastAPI + SQLAlchemy, 6 indexed files)
2. `ts_express_prisma` (TypeScript + Express + Prisma, 5 indexed files)
3. `js_mixed_controls` (JavaScript module imports + seeded `eval()` finding, 2 indexed files)

> **Scope Disclosure:** Because external `semgrep` and `osv-scanner` binaries are not installed on the local Windows evaluation host (`KI-005`), **RQ2 security metrics below reflect the native `CUSTOM_RULE` AST & pattern engine only**. Similarly, **RQ3 adversarial hallucination filtering** was exercised with an `httpx.MockTransport` external LLM stub alongside real LangGraph no-egress local execution (`LOCAL_EXTRACTIVE`), without making billable external API calls.

---

## 2. Empirical Results by Research Question

### RQ1 — Architecture, API & Database Schema Extraction Accuracy

| Extraction Task | TP | FP | FN | Precision | Recall | F1-Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Internal Module Import / Architecture Edges | 6 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |
| HTTP API Endpoints (`FastAPI`, `Express`) | 4 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |
| Database Relationships (`SQLAlchemy`, `Prisma`, incl. heuristic FK) | 3 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

### RQ2 — Security Pattern Detection (`CUSTOM_RULE` Engine)

| Metric Category | TP | FP | FN | Precision | Recall | F1-Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Seeded `CUSTOM_RULE` CWE & Secret Fixtures + Negative Controls | 3 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

- Correctly flagged seeded `custom.secret.openai_key`, `custom.py.subprocess_shell_true`, and `custom.js.eval_usage`.
- Correctly avoided false positives on benign negative controls (`subprocess.run(args, shell=False)` and clean TypeScript code).

### RQ3 — AI Copilot Citation Grounding & Egress Privacy

| Benchmark Repository | Queries Tested | Valid Citations / Total | Citation Validity Rate | Hallucinated Path Rejected |
| :--- | :---: | :---: | :---: | :---: |
| `py_fastapi_service` | 2 | 8 / 8 | 1.0000 | Yes (`true`) |
| `ts_express_prisma` | 1 | 4 / 4 | 1.0000 | Yes (`true`) |
| `js_mixed_controls` | 1 | 2 / 2 | 1.0000 | Yes (`true`) |
| **Combined** | **4** | **14 / 14** | **1.0000** | **3 / 3 (100%)** |

### RQ4 — Artifact Completeness & End-to-End Pipeline Runtime (`ms`)

| Benchmark Repository | Files | Index (ms) | Static (ms) | Sec/Debt (ms) | API/DB (ms) | Embed (ms) | Recs + PDF (ms) | Total (ms) | PDF Size (bytes) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `py_fastapi_service` | 6 | 10.39 | 21.09 | 32.00 | 12.21 | 30.79 | 189.79 | **296.27** | 5,013 |
| `ts_express_prisma` | 5 | 8.33 | 24.16 | 23.57 | 2.63 | 11.31 | 96.50 | **166.50** | 4,639 |
| `js_mixed_controls` | 2 | 6.72 | 29.59 | 43.75 | 4.02 | 10.29 | 239.07 | **333.44** | 4,621 |

All three benchmarks compiled 13/13 assessment report sections cleanly into binary multi-page PDF artifacts.
