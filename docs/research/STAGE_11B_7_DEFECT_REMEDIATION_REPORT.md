# Stage 11B.7 — Defect Remediation Report (`KI-014`, `KI-015`, `KI-016`, Ecosystem Taxonomy)

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b7-remediation-reevaluation` (uncommitted local over `bd3331e`)
- **Sealing Compliance:** All analyzer & retrieval edits were completed and frozen **before** creating/fetching and evaluating the untouched Stage 11B.7 held-out split. Zero post-eval tweaking was performed.

---

## 1. `KI-014` — Custom Express Router Aliases & Nested Mounting (`RESOLVED`)

- **File Modified:** [`packages/analysis-core/src/analysis_core/intelligence/api_extractor.py`](../../packages/analysis-core/src/analysis_core/intelligence/api_extractor.py)
- **Root Cause:** Single-file regex `\b(?:app|router)\.(get|post|...)` ignored custom Express router variable names such as `shipmentRouter` and did not resolve nested `app.use("/prefix", routerVar)` mounts across ESM/TS or CommonJS modules.
- **Fix:** Replaced single-file Express regex with a two-pass repo-aware extractor (`_strip_js_comments_preserving_lines`, `_resolve_relative_js_module`, `_parse_express_file_facts`, `_extract_express_repo_endpoints`):
  - Resolves `import express from "express"`, `import * as express from "express"`, `import { Router as ... } from "express"`, and CommonJS `require("express")` / `module.exports` / `exports.*`.
  - Proves app/router variables before emitting routes (preventing false positives on `axios.get`, `client.post`, `cache.get`, `cache.delete`).
  - Preserves legacy bare `app`/`router` snippet compatibility only when not shadowed by a non-Express declaration.
  - Propagates mount prefixes and auth middleware hints transitively with cycle guarding.
- **Tests:** `test_ki014_express_router_aliases_nested_mounts_and_negative_controls`, `test_ki014_stage11b6_diagnostic_logistics_hub_regression` (`PASS`).
- **Outcome:** Diagnostic `api_endpoints` `3/0/2 (F1=0.75)` -> **`5/0/0 (F1=1.0000)`** (`shipments.ts` also restored in `test_recommendations`). Untouched `untouched_ts_py_microgrid` **`3/0/0 (F1=1.0000)`** with **`0` false positives** on `telemetryClient.get("/not-an-endpoint")`.

---

## 2. `KI-015` — Retrieval Normalization, Citation Cutoff & Abstention (`IMPROVED — PARTIAL GENERALIZATION`)

- **Files Modified:** [`packages/ai-core/src/ai_core/embeddings.py`](../../packages/ai-core/src/ai_core/embeddings.py), [`packages/ai-core/src/ai_core/copilot_agent.py`](../../packages/ai-core/src/ai_core/copilot_agent.py)
- **Fix:**
  - Added conservative `_ENGLISH_STOP_WORDS` and `extract_query_content_tokens()` (preserving snake_case/camelCase repository identifiers and code verbs like `get`, `post`, `build`, `compute`, `verify`).
  - Added **zero-overlap collision guard** (`matched_tokens == 0 -> score = 0.0`) suppressing signed feature-hash bucket collisions.
  - De-prioritized manifest files (`package.json`, `requirements.txt`, etc.) by `×0.5` unless the query explicitly asks about packages/dependencies.
  - Added `MIN_CHUNK_CITATION_SCORE = 0.12` and `MIN_EVIDENCE_SCORE = 0.18` in `copilot_agent.py`, removing unconditional top-4 filler slicing and omitting unrelated static-summary lists during abstention.
- **Outcome (Honest Comparison):**
  - *Previously Seen Diagnostic (`12` prompts):* Abstention Recall **`0/3 (0.0000)` -> `3/3 (1.0000)`** (`P=0.7500`, `F1=0.8571`; `1` new FP abstention on `P-CL-04` due to low lexical overlap); emitted citations dropped **`48` -> `26`** (eliminating trailing score-`0.0` filler); `MRR` `0.9444 -> 0.9259`; prompt injection `2/2`.
  - *Untouched Held-Out (`8` prompts — **CRITICAL GENERALIZATION FINDING**):* `MRR = 1.0000`, `Recall@1/3/6 = 0.9000 / 1.0000 / 1.0000`, `U-MG-02` emitted strictly `1` exact citation (`0` filler), `U-MG-03` abstained correctly (`TP=1`), prompt injection `1/1`, **BUT Abstention Recall = `1/3 (0.3333)` (`FN=2`: `U-CLSX-02`, `U-MS-02`)** because a **single generic repo-name token** (`"clsx"`, `"ms"`) matched file paths and received `path_boost = +0.15`, exceeding `MIN_EVIDENCE_SCORE = 0.18` despite `0` overlap with the question's actual technical nouns (`GraphQL`/`Redis`/`PostgreSQL`/`billing`).
- **Status:** **`PARTIALLY_RESOLVED`** — requires a minimum content-token overlap ratio / IDF weighting rule (not tuned here to preserve untouched evaluation integrity; queued for Stage 11B.8).

---

## 3. `KI-016` — Sliding-Window Duplicate Refactoring Card Merging (`RESOLVED`)

- **Files Modified:** [`packages/analysis-core/src/analysis_core/static_analysis/metrics_analyzer.py`](../../packages/analysis-core/src/analysis_core/static_analysis/metrics_analyzer.py), [`packages/analysis-core/src/analysis_core/recommendations/refactoring_engine.py`](../../packages/analysis-core/src/analysis_core/recommendations/refactoring_engine.py), [`packages/analysis-core/src/analysis_core/security/debt_analyzer.py`](../../packages/analysis-core/src/analysis_core/security/debt_analyzer.py)
- **Fix:** Added `merge_duplication_blocks(blocks)` normalizing `(file_a, line_a) <= (file_b, line_b)` and merging overlapping, adjacent (`+1`), and nested windows strictly within the same file pair while keeping disjoint duplicate regions separate.
- **Tests:** `test_ki016_merge_duplication_blocks_all_window_geometries` (overlapping, adjacent, nested, disjoint, non-identical `0` cards) (`PASS`).
- **Outcome:** Diagnostic `tariffCalc.ts` dropped **`11` cards -> `1` consolidated card**; untouched `untouched_ts_py_microgrid` 12-line duplicate collapsed to **`1` consolidated card**; clean repos `0` cards. *(Structural grounding verified; human usefulness remains `NOT_EVALUATED`.)*

---

## 4. Canonical Dependency Ecosystem Taxonomy (`RESOLVED`)

- **File Added:** [`packages/analysis-core/src/analysis_core/static_analysis/ecosystem_taxonomy.py`](../../packages/analysis-core/src/analysis_core/static_analysis/ecosystem_taxonomy.py) (exported via `analysis_core.static_analysis`)
- **Design:** Canonical names aligned to OSV/PURL (`PyPI`/`pypi`, `npm`/`npm`, `Go`/`golang`, `Cargo`/`cargo`, `Maven`/`maven`, `RubyGems`/`gem`, `Packagist`/`composer`, `NuGet`/`nuget`), alias table (`python` -> `PyPI`, `javascript`/`typescript`/`node`/`yarn`/`pnpm` -> `npm`), preserves original raw identifier, unknown ecosystems flagged `is_known=False`, and `canonical_dependency_key()` keeps `PyPI:requests` != `npm:requests`.
- **Outcome:** Diagnostic `declared_dependencies`: strict **`0/4/4` (`F1=None`)** vs canonical **`4/0/0` (`F1=1.0000`)** (historical ground-truth labels untouched).
