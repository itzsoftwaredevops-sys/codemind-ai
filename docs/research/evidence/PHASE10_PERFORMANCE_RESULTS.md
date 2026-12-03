# CODEMIND AI — Phase 10 Performance & Scale Results (Workstream 10.8)

**Executed Timestamp:** `2026-12-03T14:17:30.444966+00:00`  
**Host:** `Windows-11-10.0.22000-SP0` · Python `3.14.5` · CPUs: `8`  
**JSON Telemetry Artifact:** [`scale_benchmarks_phase10.json`](./scale_benchmarks_phase10.json)

---

## 1. Stage-by-Stage Scaling Matrix (Synthetic Mixed Python/TypeScript Corpora)

| Tier | Indexed Files | ZIP Extract (ms) | Indexing (ms) | Static + Graph (ms) | Security + Debt (ms) | Chunk + Embed (ms) | AI Local RAG (ms) | Recs + PDF (ms) | Total Wall (ms) | Peak Traced Mem |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Small (~100 files) | 102 | 168.01 | 143.87 | 135.18 | 62.55 | 445.1 | 153.61 | 223.28 | **1402.6** | 6.32 MB |
| Medium (~1,000 files) | 1002 | 3096.22 | 3522.62 | 1162.1 | 453.43 | 4348.44 | 1142.14 | 369.07 | **14744.58** | 53.89 MB |
| Large (~5,000 files) | 5002 | 6782.51 | 60353.76 | 5903.54 | 2328.91 | 5159.73 | 1203.44 | 538.45 | **85633.56** | 83.08 MB |

## 2. Concurrent Execution Telemetry

- **Concurrent Workers Tested:** `4` simultaneous `100`-file repositories via `ThreadPoolExecutor`
- **Combined Parallel Wall Duration:** `4284.74 ms`
- **Per-Job Wall Durations:** `[3295.74, 3411.17, 2974.95, 2768.26] ms`

## 3. Observations & Engineering Notes

- Measured strictly using live Python `time.perf_counter()`, `time.process_time()`, and `tracemalloc.get_traced_memory()` inside the workspace engine.
- These measurements reflect deterministic analysis + local feature-hash embeddings + `LOCAL_EXTRACTIVE` RAG on controlled synthetic multi-language repos; external `semgrep`/`osv-scanner` CLI subprocesses and networked PostgreSQL/Redis broker round-trips add I/O overhead measured separately in container CI.
