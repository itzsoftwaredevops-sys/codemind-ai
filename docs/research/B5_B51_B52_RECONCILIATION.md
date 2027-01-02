# B5, B5.1, and B5.2 Configuration Reconciliation (Stage 11B.11.1 Phase E)

- **Date:** `2027-01-02`
- **Branch:** `feat/stage-11b11-real-world-grounding`

## 1. Exact System Identities & Frozen Manifests

| System | Commit / State | Configuration Manifest | Manifest SHA-256 | Role |
|---|---|---|---|---|
| **`B5`** | `41f8b5c2ec7188da8ff55249af2efdb742072c85` | [`docs/research/B5_CONFIGURATION_MANIFEST.json`](./B5_CONFIGURATION_MANIFEST.json) | `555e4ef55482bd7d82a92e5d52554bac792a9bfcbbe3ec32f6427c1ecab45cec` | Original Stage 11B.11 frozen baseline (8-repo S11 run) |
| **`B5.1`** | `ece8f477967e6af8b037b1cbf3878bced3f801bb` | Post-CI metadata structural listing fix on top of `B5` | Commit tree `881f4cf8cee3ffd82002ce63f450fb50d105a82f` | Added `"exist"`/`"exists"` stop-words, extended `_REPO_LISTING_PHRASE_RE` for endpoint/model/table listings, and rendered `API routes` / `Database tables` lines in `_build_metadata_response` |
| **`B5.2`** | Frozen working tree (Stage 11B.11.1, `schema 1.0.1`) | [`docs/research/B5_2_CONFIGURATION_MANIFEST.json`](./B5_2_CONFIGURATION_MANIFEST.json) | `33c3506326332519326006d2faf8b18fd2f157dce249bcde98e4dfb1d2d8cc47` | Preserves `B5.1` + adds Python library entry-point intelligence (incl. list-form `[tool.setuptools].packages`), PEP 735 `[dependency-groups]`, bounded tenant-isolated retrieval LRU cache (`PreparedChunkIndex`), sparse cosine, cached vocabs, and `DEVELOPMENT_SCRIPT` deprioritization |

### Frozen `B5.2` Source SHA-256 Digests

- `packages/ai-core/src/ai_core/embeddings.py`: `83238b8dc6781f8830614ee70fa4f69d43a54325a4570df4630f6990f4baddd1`
- `packages/ai-core/src/ai_core/copilot_agent.py`: `150c36cf53a84890e38ab58470ced627f7b5ba74ad5c1a477748768df1da6f09`
- `packages/analysis-core/src/analysis_core/static_analysis/dependency_analyzer.py`: `0fc6938a45f05dea6978d58f496f788d91db9d99fdea43d245db9519f21d105e`
- `packages/analysis-core/src/analysis_core/static_analysis/entrypoint_analyzer.py`: `9f453821ce8f93cd2c2b67f1a0d90dbac133d66a8135fac31025454d78f3e069`

> **Pre-Evaluation Crash Fix & Re-Freeze Note:** Draft freeze `ea429893c9d416732ea0907e48544fcede0912a391824e467ce235f09fe4efc4` crashed with `AttributeError` in `entrypoint_analyzer.py:417` on list-form `[tool.setuptools].packages` (`pytest-dev/pluggy`, `pytest-dev/iniconfig`) before any Phase I metrics were produced. It was defensively patched (nested `dict` guards, list-form `packages`, and `package-dir` roots), covered by a regression test, and re-frozen (`33c3506326332519326006d2faf8b18fd2f157dce249bcde98e4dfb1d2d8cc47`) prior to executing Phase I from scratch.
- `apps/api/src/codemind_api/services/ai_service.py`: `208d3841d4a1be92683badef5d3abb776ddf4c8755d1cae3f445f1554feda633`
- `packages/analysis-core/src/analysis_core/ingestion/indexer.py`: `637a3a18d78f582038850b34c503984f8b37db174941c0a3adb9ab3fd76e9ac5` (unchanged from `B5`)
- `packages/analysis-core/src/analysis_core/static_analysis/pipeline.py`: `ad4cedd354f30d2bbf6b26b64516a70cf60da1aad870fe2e7fd100da96ac9a9f` (unchanged from `B5`)

## 2. Paired Diagnostic Verification (`B5` vs `B5.1` vs `B5.2`)

Executed via isolated read-only module loading (`git show 41f8b5c:...` for `B5`, `git show ece8f47:...` for `B5.1`, frozen working tree for `B5.2`) on identical `src/app.py` + `src/models.py` fixture inputs (`structural_context` containing `GET /items` and table `items`):

| Diagnostic Prompt | `B5` (`41f8b5c`) | `B5.1` (`ece8f47`) | `B5.2` (Frozen) |
|---|---|---|---|
| `"Which endpoints and database models exist in this repository?"` | `CODE_BEHAVIOR` / `INSUFFICIENT_EVIDENCE` (`0` cites, `GET /items`=False, table `items`=False) | `REPO_METADATA` / `ANSWERED` (`2` cites, `GET /items`=True, `Database tables (1 total): items`=True) | `REPO_METADATA` / `ANSWERED` (`2` cites, `GET /items`=True, `Database tables (1 total): items`=True) |
| `"What programming languages and entry points does this repository use?"` | `REPO_METADATA` / `ANSWERED` (`2` cites, `GET /items`=False, table `items`=False) | `REPO_METADATA` / `ANSWERED` (`2` cites, `GET /items`=True, `Database tables (1 total): items`=True) | `REPO_METADATA` / `ANSWERED` (`2` cites, `GET /items`=True, `Database tables (1 total): items`=True) |
| `"Which PostgreSQL Prisma schema stores active browser sessions?"` | `CODE_BEHAVIOR` / `INSUFFICIENT_EVIDENCE` (`0` cites) | `CODE_BEHAVIOR` / `INSUFFICIENT_EVIDENCE` (`0` cites) | `CODE_BEHAVIOR` / `INSUFFICIENT_EVIDENCE` (`0` cites) |

**Conclusion:** `B5.1` fixed structural endpoint/model listing without weakening false-premise abstention, and frozen `B5.2` preserves `B5.1`'s exact metadata and abstention behavior while adding Python entry-point intelligence, PEP 735 parsing, and bounded tenant-isolated retrieval caching. All three systems (`B5`, `B5.1`, `B5.2`) are compared head-to-head on identical fresh inputs in Phase I (`STAGE_11B_11_1_EVALUATION_RESULTS.md`).
