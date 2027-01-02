# Stage 11B.11.1 — Retrieval Performance Optimization Report (Phase H)

- **Date:** `2027-01-02`
- **Modified Files:**
  - [`packages/ai-core/src/ai_core/embeddings.py`](../../packages/ai-core/src/ai_core/embeddings.py)
  - [`packages/ai-core/src/ai_core/copilot_agent.py`](../../packages/ai-core/src/ai_core/copilot_agent.py)
  - [`apps/api/src/codemind_api/services/ai_service.py`](../../apps/api/src/codemind_api/services/ai_service.py)

## 1. Measured Bottlenecks in `B5.1`

Profiling a 400-chunk repository workload without `tracemalloc` instrumentation identified:
- Dense 1536-dim cosine similarity across all chunks on every query (`118.1 ms` of `211.3 ms` rank time).
- Repeated per-query tokenization and stemming expansion (`47.8 ms`).
- Duplicate `build_vocab` passes (`50.3 ms` called `2x` per Copilot turn).
- Total `full_agent` latency: `329.9 ms` (`rank=211.3 ms`).

## 2. Implemented Safe Optimizations (`B5.2`)

- **Immutable `PreparedChunkIndex` & `PreparedChunkEntry`:** precomputes normalized tokens, stemming sets, term frequencies, sparse vectors, and source-scoped vocabularies (`all_vocab`, `non_ci_impl_vocab`, `vocab_by_source_type`) reused directly inside `copilot_agent.py`.
- **Bounded Tenant-Isolated LRU Cache:** `_MAX_PREPARED_INDEX_CACHE = 32`, keyed strictly on `(cache_scope, full_content_sha256, enable_stemming)`. Caching is **completely disabled** when `cache_scope is None` so un-scoped callers cannot leak context across tenants.
- **API Scope Wiring:** `ai_service.py` supplies `cache_scope=f"{workspace.id}:{project.id}:{target_run.id}"`.
- **Sparse Query-Side Cosine:** `_sparse_cosine` computes exact dot products over active sparse coordinates instead of iterating 1536 dense dimensions.
- **Observability / Reset Helpers:** `clear_retrieval_index_cache()` and `get_retrieval_index_cache_stats()`.

## 3. Apples-to-Apples Benchmark Results (400 Chunks, No `tracemalloc`)

| Measurement | `B5.1` Baseline | `B5.2` Optimized | Comparison |
|---|---:|---:|---|
| Rank time (cold miss) | `211.3 ms` | `388.3 ms` | `+83.8%` one-time index build cost |
| Rank time (warm median) | `211.3 ms` | `76.9 ms` | **`2.75x` faster (`-63.6%`)** |
| Full agent (cold miss) | `329.9 ms` | `446.5 ms` | `+35.3%` one-time index build cost |
| Full agent (warm median) | `329.9 ms` | `75.0 ms` | **`4.40x` faster (`-77.3%`)** |
| Full agent (warm max) | — | `87.5 ms` | — |
| Tenant/repo switch (cache miss) | — | `409.7 ms` | Confirms isolation (no cross-repo hit) |
| Cache stats after 2-repo run | — | `entries=2, maxsize=32, hits=10, misses=2` | Bounded LRU |

- **Memory Measurement (separate `tracemalloc` run):** peak memory `4.71 MB` for `2` cached 400-chunk repositories. (Initial `tracemalloc`-instrumented timing was discarded for latency comparisons because `tracemalloc` distorted timings to `cold_rank=1494.9 ms` / `warm_median=463.8 ms`.)

## 4. Trade-Offs & Limitations

- First query against an uncached `(workspace, project, run, content_sha)` pays a one-time index build overhead (`~177 ms` on rank / `~117 ms` on full agent at 400 chunks). Workloads performing exclusively single-shot cold queries will be slower than `B5.1` until reused.
- Cache is process-local in memory (`maxsize=32`); multi-worker deployments do not share cache entries across OS processes.
- Additional cold/warm timings across the fresh 5-repo Phase I dataset are recorded in `STAGE_11B_11_1_EVALUATION_RESULTS.md`.
- Isolation verified by [`tests/unit/test_stage11b11_1_perf_and_isolation.py`](../../tests/unit/test_stage11b11_1_perf_and_isolation.py) (including cross-workspace non-leakage and sparse-vs-dense equivalence).
