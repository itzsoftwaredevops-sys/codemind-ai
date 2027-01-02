# Stage 11B.11 — Comparative Results (`B3` vs Verbatim `B4` vs Frozen `B5`)

- **Date:** `2027-01-02`
- **Dataset:** `stage11b11-untouched-real-world-8repos` (`8` fresh permissive-license public repos, `80` pre-registered prompts; `64` core binary + `8` `partial_evidence` + `8` `ambiguous`)
- **Frozen `B5` Manifest SHA-256:** `555e4ef55482bd7d82a92e5d52554bac792a9bfcbbe3ec32f6427c1ecab45cec`
- **Verbatim `B4` Source:** `git show 28a4fbb7:packages/ai-core/src/ai_core/{embeddings,copilot_agent}.py`
- **Evidence Bundle:** [`docs/research/evidence/stage-11b11-2027-01-02/`](./evidence/stage-11b11-2027-01-02/) (`SHA256SUMS.txt`: `5c1e8f69e831dab8b93d30056ae5dbc0b64d55d66eb511c414f886b69573a247`)
- **Execution Mode:** `LOCAL_EXTRACTIVE` only · `0` external LLM calls · **₦0** spent · Peak Python tracemalloc: **`51.56 MB`**.

## 1. Headline Aggregate Comparison

| Metric | `B3` Lexical (`0.25`) | `B4` Verbatim (`28a4fbb7`) | **`B5` Frozen (Stage 11B.11)** | Target | Status |
|---|---:|---:|---:|---|---|
| Core Abstention `TP / FP / FN / TN` (`n=64`) | `7 / 0 / 17 / 40` | `9 / 0 / 15 / 40` | **`24 / 0 / 0 / 40`** | — | — |
| Abstention Precision | `1.0000` | `1.0000` | **`1.0000`** | `>= 0.85` | PASS |
| Abstention Recall | `0.2917` | `0.3750` | **`1.0000`** | `>= 0.85` | PASS |
| Abstention F1 | `0.4517` | `0.5455` | **`1.0000`** | — | — |
| Answer Coverage (Full `SUFFICIENT`, `n=40`) | `1.0000` | `1.0000` | **`1.0000` (`40/40`)** | `>= 0.90` | PASS |
| Incorrect Abstention Rate | `0.0000` | `0.0000` | **`0.0000`** | — | — |
| False-Premise Rejection (`n=16`) | — | `2/16` (`0.1250`, `14` partial) | **`16/16` (`1.0000`)** | `>= 0.85` | PASS |
| Metadata Accuracy (`n=8`) | — | `4/8` (`0.5000`) | **`7/8` (`0.8750`)** | — | 1 miss (`RW11-AS-03`) |
| Retrieval MRR (`n=40`) | `0.5400` | *not logged* | **`0.8600`** | — | `+0.3200` vs `B3` |
| Retrieval Recall@1 / @3 / @6 | `0.400 / 0.675 / 0.775` | *not logged* | **`0.800 / 0.900 / 0.975`** | — | `2× R@1` vs `B3` |
| Structural Citation Validity | `287/287` (`1.0000`) | `265/265` (`1.0000`) | **`166/166` (`1.0000`)** | `= 1.00` | PASS |
| Overlapping Redundant Citations | `51` | `0` | **`0`** | `= 0` | PASS |
| Agent-Assisted Citation Relevance (`0` human raters) | `58/287` (`0.2021`) | `78/265` (`0.2943`) | **`95/166` (`0.5723`)** | — | `~1.9× B4` |
| Atomic Claim Unsupported Rate (*agent-assisted*) | `98/287` (`0.3415`) | `25/265` (`0.0943`) | **`0/166` (`0.0000`)** | `<= 0.10` | PASS (*agent-assisted*) |
| Provider Attribution Accuracy (`n=80`) | `80/80` (`1.0000`) | `80/80` (`1.0000`) | **`80/80` (`1.0000`)** | `= 1.00` | PASS |
| Median / p95 / Max Latency (ms) | `590.94 / 1153.08 / 1510.82` | `2616.20 / 5038.53 / 6310.89` | `2964.20 / 5545.46 / 6171.06` | — | `+13.3%` median vs `B4` |

## 2. Dedicated Non-Binary Slices (`B5` Frozen)

- **`partial_evidence` (`n=8`):** **`7/8`** returned `PARTIAL_EVIDENCE` (clearly separating verified facts from unverified premise), `1/8` (`RW11-MG-09`) conservatively abstained (`INSUFFICIENT_EVIDENCE`, `citations=[]`), **`0/8`** falsely returned `SUFFICIENT_EVIDENCE`.
- **`ambiguous` (`n=8`):** **`8/8`** returned `AMBIGUOUS_QUERY` (`citations=[]`).

## 3. Dependency & Entry-Point Intelligence (`n=8` Fresh Repos)

- **Direct Runtime Manifest Dependencies:** `TP=36`, `FP=0`, `FN=0` (**`P=1.0000`, `R=1.0000`, `F1=1.0000`**), plus `uv.lock` resolved totals: `itsdangerous=67`, `flask-sqlalchemy=76`, `asyncer=80`.
  - **Honest Gap:** PEP 735 `[dependency-groups]` in `pyproject.toml` (`itsdangerous`, `flask-sqlalchemy`, `asyncer`) are not yet parsed as direct dev groups (recorded in `limitations`).
- **Entry-Point Top-3 Accuracy:** **`4/8` (`50.0%`)** — JavaScript **`4/4` (`100%`)**, Python libraries **`0/4` (`0%`)**.
  - **Honest Gap:** Importable Python libraries without `create_app`, `__main__.py`, or `[project.scripts]` are not yet classified as `LIBRARY_EXPORT`; on `fastapi/asyncer` (`RW11-AS-03`), `scripts/*.py` with `if __name__ == "__main__":` outranked `asyncer/__init__.py`.

## 4. Per-Repository Abstention F1 (`B4` vs `B5`, `8` Core Prompts Each)

| Repository | Files | Chunks | `B4` F1 | **`B5` F1** | Entrypoint Top-3 | Direct Deps |
|---|---:|---:|---:|---:|:---:|:---:|
| `pallets/itsdangerous` | 50 | 242 | `0.5000` | **`1.0000`** | No (Py lib) | `0/0` (`67` lock) |
| `encode/databases` | 50 | 450 | `0.8000` | **`1.0000`** | No (Py lib) | `22/22` |
| `pallets-eco/flask-sqlalchemy` | 95 | 457 | *undef* (`TP=0`) | **`1.0000`** | No (Py lib) | `2/2` (`76` lock) |
| `fastapi/asyncer` | 128 | 294 | `0.8000` | **`1.0000`** | No (`scripts/`) | `3/3` (`80` lock) |
| `expressjs/cors` | 17 | 45 | `0.5000` | **`1.0000`** | Yes (`lib/index.js`) | `2/2` |
| `expressjs/morgan` | 18 | 76 | `0.5000` | **`1.0000`** | Yes (`index.js`) | `5/5` |
| `fastify/fastify-cors` | 23 | 84 | `0.5000` | **`1.0000`** | Yes (`index.js`) | `2/2` |
| `tj/commander.js` | 221 | 825 | `0.5000` | **`1.0000`** | Yes (`index.js`) | `0/0` (`10` dev) |

## 5. Publication-Quality Visualizations (`10` SVG + PNG Pairs)

All generated under [`docs/research/evidence/stage-11b11-2027-01-02/charts/`](./evidence/stage-11b11-2027-01-02/charts/):
`01_b4_vs_b5_abstention`, `02_controlled_vs_real_world`, `03_false_premise_rejection`, `04_answer_coverage`, `05_repository_level_performance`, `06_dependency_extraction_metrics`, `07_citation_reliability`, `08_entrypoint_classification`, `09_latency_comparison`, `10_confusion_matrices`.

> **Review Method Disclosure:** Atomic claim support (`0/166` unsupported for `B5`) and citation relevance (`95/166`) reflect **agent-assisted deterministic checks** (`human_raters=0`, `inter_rater_agreement="N/A"`). They are **not** independent human semantic evaluations.
