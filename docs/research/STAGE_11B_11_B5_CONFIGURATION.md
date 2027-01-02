# Stage 11B.11 — Frozen `B5` Experimental Configuration

- **System ID:** `B5_stage11b11_frozen`
- **Freeze Date:** `2027-01-02`
- **Manifest:** [`docs/research/B5_CONFIGURATION_MANIFEST.json`](./B5_CONFIGURATION_MANIFEST.json)
- **Manifest SHA-256:** `555e4ef55482bd7d82a92e5d52554bac792a9bfcbbe3ec32f6427c1ecab45cec`
- **Pre-Freeze Gate:** `ruff check` (`0` errors), `mypy` (`0` issues across `39` source files), `31/31` targeted unit tests passed, `DIAG_TMP_CLEANED = True`.

## Frozen Source Digests (SHA-256)

| File | SHA-256 |
|---|---|
| `packages/ai-core/src/ai_core/embeddings.py` | `04315a42b89348818c1daa8d4b7e23c779201ed8198153665736b8fb373cfc18` |
| `packages/ai-core/src/ai_core/copilot_agent.py` | `60a3a64753d54da6dc147c7e4f318f7d5bfe428c6d44cbe703c0cb9e41b07e2a` |
| `packages/analysis-core/src/analysis_core/ingestion/indexer.py` | `637a3a18d78f582038850b34c503984f8b37db174941c0a3adb9ab3fd76e9ac5` |
| `packages/analysis-core/src/analysis_core/static_analysis/dependency_analyzer.py` | `fdebb3afe7534c3cbb6b45c79fd63a5730962fac97ac971c991aec5870a0b39b` |
| `packages/analysis-core/src/analysis_core/static_analysis/entrypoint_analyzer.py` | `d6a0e4a22dacbf252b6aab9f68844dee1583b801d875851c95038e71191ba6ff` |
| `packages/analysis-core/src/analysis_core/static_analysis/pipeline.py` | `ad4cedd354f30d2bbf6b26b64516a70cf60da1aad870fe2e7fd100da96ac9a9f` |

## Consumed Diagnostic Result (NOT Untouched Evidence)

- **Corpus:** 5 Stage 11B.10 verified-MIT public repos (`22` prompts, consumed diagnostic only)
- **Abstention (`B4 -> B5`):** `TP 3 -> 10`, `FP 0 -> 0`, `FN 7 -> 0`, `TN 12 -> 12` (`F1 0.4615 -> 1.0000`)
- **`flask-realworld` Deps:** `0 -> 45` (`DIRECT=16`, `DEV=4`, `TRANSITIVE=25`)
- **Metadata Entrypoints:** `RW-MB-03` -> `app/__init__.py`, `microblog.py`, `config.py`, `app/cli.py`; `RW-PK-02` -> `packages/polka/index.js`, `packages/send-type/index.js`, `packages/send/index.js`, `packages/url/index.js`.

> **Freeze Lock:** No edits to the six frozen files above are permitted prior to completion of the untouched Stage 11B.11 8-repository evaluation.
