# Stage 11B.11 — Dataset & Leakage Audit

- **Date:** `2027-01-02`
- **Registry:** [`docs/research/DATASET_REGISTRY_V6.json`](./DATASET_REGISTRY_V6.json) (`v1`–`v5` preserved untouched)
- **Ground Truth:** [`docs/research/evidence/stage-11b11-2027-01-02/real_world_s11_ground_truth.json`](./evidence/stage-11b11-2027-01-02/real_world_s11_ground_truth.json)
- **Leakage Audit Output:** [`docs/research/evidence/stage-11b11-2027-01-02/real_world_s11_leakage_audit.json`](./evidence/stage-11b11-2027-01-02/real_world_s11_leakage_audit.json)

## 1. Eight Brand-New Permissive-License Public Repositories (`UNTOUCHED_REAL_WORLD_S11`)

| Repo Key | Full Name | License | Pinned Commit SHA | Lang | Files | Chunks | Prompts |
|---|---|---|---|---|---:|---:|---:|
| `rw11_itsdangerous` | `pallets/itsdangerous` | BSD-3-Clause | `672971d66a2ef9f85151e53283113f33d642dabd` | Python | 50 | 242 | 10 |
| `rw11_databases` | `encode/databases` | BSD-3-Clause | `ae3fb16f40201d9ed0ed31bea31a289127169568` | Python | 50 | 450 | 10 |
| `rw11_flask_sqlalchemy` | `pallets-eco/flask-sqlalchemy` | BSD-3-Clause | `80ac6ef26bd12a6b5472a494d541a7d2442a38a4` | Python | 95 | 457 | 10 |
| `rw11_asyncer` | `fastapi/asyncer` | MIT | `b20005fba3713e3b46792540983db3bc061456a2` | Python | 128 | 294 | 10 |
| `rw11_cors` | `expressjs/cors` | MIT | `5317ebe670db2aaebc1d496eb5d33493deefb3ed` | JavaScript | 17 | 45 | 10 |
| `rw11_morgan` | `expressjs/morgan` | MIT | `b1272e70812dbc504321eeb5a43d14b0822c150d` | JavaScript | 18 | 76 | 10 |
| `rw11_fastify_cors` | `fastify/fastify-cors` | MIT | `0061d6d8912b775ab01114f5cf9a0e29bb56db72` | JavaScript | 23 | 84 | 10 |
| `rw11_commander` | `tj/commander.js` | MIT | `6d7d1143f1a681dae2116f216cf255212a6208f8` | JavaScript | 221 | 825 | 10 |

**Total:** `8` repositories · `602` files · `2,473` chunks · `80` pre-registered questions (`40` core answerable + `24` core unanswerable/false-premise + `8` `partial_evidence` + `8` `ambiguous`).

## 2. Leakage & Overlap Audit Results

- **Repository identity overlap with prior splits (`v1`–`v5` + Stage 11B.10):** **`0`** (`clean`).
- **Commit SHA overlap with prior splits:** **`0`** (`clean`).
- **Exact duplicate question strings across the 80 prompts:** **`9`** (`unique_questions = 71/80`, causing automated `clean = false` flag).
  - **Cause (transparent disclosure):** Standardized cross-repo metadata prompt `"List the files inside this repository structure."` (`7` repeats across `8` repos) and dependency prompt `"What dependencies are listed/declared in package.json?"` (`2` repeats across JS repos). Zero duplicate code-behavior or false-premise questions.
- **Stage 11B.10 Corpus Reclassification:** All `5` Stage 11B.10 repos (`22` prompts) are permanently reclassified as `CONSUMED_DIAGNOSTIC_S10` and excluded from untouched headline evaluation.
- **Ground-Truth Independence:** Authored directly from inspected source files, manifests, and AST symbols **prior** to running `scripts/evaluate_stage_11b11.py`. Third-party code was never executed and dependencies were never installed.
- **Safety Cleanup:** Disposable download folder cleaned (`RW_TMP_CLEANED = True`).
