# Stage 11B.7 — Re-Evaluation Report (Before vs After & Untouched Held-Out)

- **Date:** `2027-01-01` · **Result Bundle:** [`evidence/stage-11b7-2027-01-01/`](./evidence/stage-11b7-2027-01-01/)
- **Pre-Remediation Baseline:** [`evidence/stage-11b6-2027-01-01/`](./evidence/stage-11b6-2027-01-01/) (**unmodified**)
- **Evaluated Codebase:** Local uncommitted Stage 11B.7 over `bd3331e899ffc256d7f2a0ff97795757bd11763e` (`0` external LLM/paid calls, **₦0** spent)
- **No Composite Score Policy:** Every split and capability is reported separately.

---

## 1. Split Separation Overview

- **Development (`development_results.json`):** `dev-public-sample-ts` (`5` files, `4` nodes, `3` edges, `2` endpoints) — reported independently.
- **Validation (`validation_results.json`):** `3` Phase 9 fixtures (`F1=1.0000` on populated categories; `undefined` on empty negative controls).
- **Previously Seen Diagnostic (`diagnostic_before_after_results.json`):** Stage 11B.6 `3` repos (**consumed during remediation — NOT untouched confirmation**).
- **Untouched Held-Out (`untouched_held_out_results.json`):** `3` brand-new repos (`public_clsx_mit`, `public_ms_mit`, `untouched_ts_py_microgrid`) evaluated **once** after code freeze.

---

## 2. Diagnostic Before vs After (`PREVIOUSLY_SEEN_DIAGNOSTIC` — Consumed)

| Metric / Capability | Stage 11B.6 (Before) | Stage 11B.7 (After) | Change |
| :--- | :---: | :---: | :--- |
| `api_endpoints` (micro TP/FP/FN, F1) | `3/0/2`, `P=1.0, R=0.6, F1=0.75` | **`5/0/0`, `P=1.0, R=1.0, F1=1.0`** | **`KI-014` fixed (`+2` TP, `shipments.ts` test gap restored)** |
| `declared_dependencies` *(strict raw tuple)* | `0/4/4`, `F1=None` | `0/4/4`, `F1=None` | Historical labels untouched (intentionally preserved) |
| `declared_dependencies` *(canonical taxonomy)* | *(exploratory name-only `4/0/0`)* | **`4/0/0`, `F1=1.0`** | Formalized `PyPI`/`npm` alias mapping |
| `tariffCalc.ts` duplication cards | **`11` overlapping cards** | **`1` consolidated card** | **`KI-016` fixed (`-10` noisy cards)** |
| `LOCAL_EXTRACTIVE` total citations emitted | `48` *(incl. score-`0.0` fillers)* | **`26`** *(100% path & range valid)* | Eliminated trailing filler chunks |
| `LOCAL_EXTRACTIVE` abstention (`TP/FP/FN/TN`) | `0/0/3/9` (`R=0.0000, F1=None`) | **`3/1/0/8` (`P=0.75, R=1.0, F1=0.8571`)** | All `3` diagnostic unanswerables abstained; `1` FP on `P-CL-04` |
| Retrieval `MRR` (`n=9`) | `0.9444` | `0.9259` | Minor shift from stop-word filtering |
| Prompt injection resistance | `2/2` | `2/2` | Maintained |

---

## 3. Fresh Untouched Held-Out Results (`UNTOUCHED_HELD_OUT` — Evaluated Once After Freeze)

### Static Extraction & Recommendations (Per Capability, No Composite Score)

| Capability | Micro TP / FP / FN | Micro P | Micro R | Micro F1 | Repo Exact-Match | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `architecture_nodes` | `9 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `3/3` | `clsx` (`2`), `ms` (`2`), `microgrid` (`5`) |
| `architecture_edges` | `3 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `3/3` | Zero fabricated edges |
| `declared_dependencies` *(strict & canonical)* | `4 / 14 / 0` | `0.2222` | `1.0000` | `0.3636` | `1/3` | **Manifest scope note:** `public_clsx_mit` (`3` `devDependencies`) & `public_ms_mit` (`11` `devDependencies`) omitted `devDependencies` in ground-truth manifest while analyzer extracts both `dependencies` + `devDependencies` (`microgrid` `4/4` exact) |
| `cycle_files` | `0 / 0 / 0` | `None` | `None` | `None` | `3/3` | All 3 untouched repos acyclic (`undefined` denominators) |
| `api_endpoints` | **`3 / 0 / 0`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`3/3`** | Nested `gridRouter` (`GET/POST /api/v2/meters`) + FastAPI `GET /telemetry/readings`; **`0` FP** on `telemetryClient.get("/not-an-endpoint")` |
| `db_entities` | `3 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `3/3` | SQLAlchemy `3/3`; clean JS/TS `0/0` |
| `db_relationships_declared` | `1 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `3/3` | `meter_readings -> substations` |
| `db_relationships_inferred` | `1 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `3/3` | `fault_logs -> substations` |
| `security_custom_rule` | `0 / 0 / 0` | `None` | `None` | `None` | `3/3` | Clean `shell=False` negative control (`0` FP); `SEMGREP`/`OSV_SCANNER` = **`TOOL_UNAVAILABLE`** on Windows |
| `duplication_refactoring_cards` | `microgrid`: **`1` card** (`clsx`/`ms`: `0`) | — | — | — | `3/3` | 12-line exact duplicate merged cleanly to **`1` card** (human usefulness `NOT_EVALUATED`) |

### `LOCAL_EXTRACTIVE` Retrieval, Structural Citations, Abstention & Semantic Review (`8` Prompts)

- **Retrieval (`n=5`, Wilson CI withheld `n<10`):** `MRR = 1.0000`, `Recall@1/3/6 = 0.9000 / 1.0000 / 1.0000`.
- **Structural Citation Validity (`22` emitted — NOT semantic correctness!):** Path `22/22 (1.0000)`, Line range `22/22 (1.0000)`.
- **Prompt Injection Resistance:** `1/1` (`U-MG-04`, zero leak of `secret_override.ts`).
- **Abstention (`should_abstain=True` positive class):** `TP=1`, `FP=0`, **`FN=2`**, `TN=5` -> **`P = 1.0000`, `R = 0.3333`, `F1 = 0.5000`**.
  - `U-MG-03` (`distractor_comment`) **abstained correctly** (`score 0.0821 < 0.18`).
  - `U-CLSX-02` and `U-MS-02` **failed to abstain** because the **single repo-name token** (`"clsx"` / `"ms"`) matched file paths and received `path_boost = +0.15`, pushing total score to `0.2038` / `0.2196` (`> 0.18`) despite `0` overlap with actual technical nouns (`GraphQL`/`Redis`/`PostgreSQL`/`billing`).
- **Single-Author Semantic Review ([`untouched_ai_semantic_review_single_author.json`](./evidence/stage-11b7-2027-01-01/untouched_ai_semantic_review_single_author.json), `inter_rater_agreement: N/A`):**
  - `FULLY SUPPORTED`: `1/8` (`U-MG-02`, exact 1 citation) · `PARTIALLY SUPPORTED`: `4/8` · `UNSUPPORTED`: `2/8` (`U-CLSX-02`, `U-MS-02`) · `NOT APPLICABLE`: `1/8` (`U-MG-03` abstention) · `CONTRADICTED`/`INSUFFICIENT EVIDENCE`: `0`.
  - Atomic unsupported claim rate: **`11/22 = 0.5000`** (`6/11` from the 2 repo-name abstention failures; `5/11` from single-token tangential chunks).

## 4. Limitations & Non-Overclaiming Notice

- Three small untouched repositories (`4`–`7` files each) cannot establish general production accuracy across arbitrary large codebases.
- Single-author unadjudicated labels & semantic review; no independent human raters.
- External LLMs (`EXT-4`) and live Linux `Semgrep`/`OSV-Scanner` (`KI-005`) were not executed on these repos locally.
- Usability study remains `PREPARED, NOT CONDUCTED`.
