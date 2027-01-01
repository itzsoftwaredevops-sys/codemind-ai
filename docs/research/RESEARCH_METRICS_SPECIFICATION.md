# Research Metrics Specification — CODEMIND AI

**Status:** Formulas & Edge-Case Rules Implemented in [`scripts/run_research_evaluation.py`](../../scripts/run_research_evaluation.py) and tested in [`tests/unit/test_research_evaluation_metrics.py`](../../tests/unit/test_research_evaluation_metrics.py).

## 1. Classification & Extraction Metrics (RQ1 & RQ2)

Let `TP = |Expected ∩ Actual|`, `FP = |Actual \ Expected|`, `FN = |Expected \ Actual|`.

- **Precision:** `TP / (TP + FP)`
- **Recall:** `TP / (TP + FN)`
- **F1 Score:** `2 × Precision × Recall / (Precision + Recall)`

### Undefined-Denominator Handling (Explicit, No Silent Coercion)

| Condition | Returned Value | Flag Set | Academic Reporting Rule |
| :--- | :---: | :---: | :--- |
| `TP + FP == 0` (no items predicted) | `precision = None` | `precision_undefined = True` | Report as `N/A (0 predicted)` — **do not** silently report `0.0` or `1.0` |
| `TP + FN == 0` (no ground-truth items) | `recall = None` | `recall_undefined = True` | Report as `N/A (0 expected)` (verify clean negative controls separately via `FP == 0`) |
| `precision is None` or `recall is None` or `precision + recall == 0` | `f1 = None` | `f1_undefined = True` | Exclude from macro-F1 average and disclose denominator count `n` |

## 2. AI Grounding & Factuality Metrics (RQ3)

- **Citation Precision:** `Correct supporting citations / Evaluated citations`
  - **Two-tier reporting:** (a) *Structural Bounds Precision* (automated: cited file exists and `1 <= start_line <= end_line <= file_line_count`), and (b) *Semantic Support Precision* (human audit: cited lines actually support the claim).
  - When `Evaluated citations == 0`: return `value = None`, `undefined_denominator = True`.
- **Unsupported Claim Rate:** `Unsupported factual claims / Total evaluated factual claims`
  - Decompose each answer into atomic factual claims (file names, endpoints, functions, behavior assertions) and score each as `SUPPORTED`, `UNSUPPORTED`, or `UNVERIFIABLE` against the repository snapshot.
  - When `Total evaluated factual claims == 0`: return `value = None`, `undefined_denominator = True`.

## 3. Performance & Scalability Metrics

- **Stage Latency (`ms`):** High-resolution `time.perf_counter()` per stage (`INGEST`, `STATIC_ANALYSIS`, `SECURITY`, `INTELLIGENCE`, `EMBEDDING`, `REPORT`).
- **Peak Memory (`MB`):** Recorded via OS/tracemalloc instrumentation (see `scripts/run_scale_benchmarks.py`).
- **Determinism:** Repeat runs on the same pinned commit SHA must yield identical node, edge, route, and DB entity sets.
