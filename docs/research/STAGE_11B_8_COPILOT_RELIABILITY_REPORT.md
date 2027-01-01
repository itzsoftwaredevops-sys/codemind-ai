# Stage 11B.8 — AI Copilot Reliability Report (`LOCAL_EXTRACTIVE`)

- **Date:** `2027-01-01` · **Frozen Config:** [`RETRIEVAL_CONFIGURATION_MANIFEST.json`](./RETRIEVAL_CONFIGURATION_MANIFEST.json)
- **Root-Cause Trace:** [`KI_015_ROOT_CAUSE_ANALYSIS.md`](./KI_015_ROOT_CAUSE_ANALYSIS.md)
- **Ablation Study:** [`RETRIEVAL_ABLATION_STUDY.md`](./RETRIEVAL_ABLATION_STUDY.md)
- **Semantic Review:** [`evidence/stage-11b8-2027-01-01/untouched_semantic_review_single_author.json`](./evidence/stage-11b8-2027-01-01/untouched_semantic_review_single_author.json)

---

## 1. Root Causes Diagnosed (`KI-015` — Stage 11B.7 Consumed Cases)

Exact tracing in [`KI_015_ROOT_CAUSE_ANALYSIS.md`](./KI_015_ROOT_CAUSE_ANALYSIS.md) established why Stage 11B.7 (`B1`) produced `1/3` abstention recall and `11/22` unsupported claims:

- **`U-CLSX-02` (`src/lite.js:1-11`):** `cos=0.029`, `lex=0.10`, single repo-name token `"clsx"` received unconditional `path_boost = +0.15` -> total **`0.2038`** (`> 0.18`).
- **`U-MS-02` (`src/index.ts:50-62`):** `cos=0.0532`, `lex=0.10`, single repo-name token `"ms"` received unconditional `path_boost = +0.15` -> total **`0.2196`** (`> 0.18`).
- **`P-CL-04` (`src/models.py:24-29`, `SpecimenNote`):** Un-stemmed exact matching missed `model <-> models` and `notes <-> note`, suppressing valid score to **`0.0700`**.

## 2. `B2` Architecture Implemented (Frozen Before S8 Evaluation)

1. **`packages/ai-core/src/ai_core/embeddings.py`:**
   - Conservative `_light_stem` and `_expand_token_set` (morphological variants without erasing identifiers).
   - `extract_query_profile` separating repository-name metadata tokens, identifier tokens, and `is_metadata_query`.
   - Smoothed corpus IDF `math.log((N + 1) / (df + 1)) + 1`.
   - Separate **`is_evidence_eligible`** gate decoupled from ranking score; gated `path_boost = +0.12` (never independently satisfies eligibility); ineligible chunks capped at `<= 0.10` / `0.0`.
2. **`packages/ai-core/src/ai_core/copilot_agent.py`:**
   - Frozen constants: `MIN_CHUNK_CITATION_SCORE = 0.18`, `MIN_EVIDENCE_SCORE = 0.22`, `SECONDARY_SCORE_RATIO = 0.55`, `PARTIAL_COVERAGE_THRESHOLD = 0.40`.
   - `_select_grounded_citations`: overlap deduplication within the same file + secondary-score pruning while retaining multi-file chunks that contribute new matched substantive tokens.
   - Explicit deterministic 3-state outputs: `INSUFFICIENT_EVIDENCE` (0 citations, clarification prompt + indexed languages), `PARTIAL_EVIDENCE` (reports matched/unmatched key terms), and `SUFFICIENT_EVIDENCE`.

## 3. Consumed Diagnostic Ablations (`20` Prompts, Not Untouched Confirmation)

| Config | MRR | Recall@1 | Abstention F1 (`TP/FP/FN/TN`) | Coverage | Emitted Citations |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `B0_stage11b6_exact` | `0.9643` | `0.7619` | `None` (`0/0/6/14`) | `1.0000` | `80` |
| `B1_stage11b7_exact` | `0.9524` | `0.7619` | `0.7273` (`4/1/2/13`) | `0.9286` | `48` |
| **`B2_stage11b8_full`** | **`1.0000`** | **`0.8333`** | **`1.0000` (`6/0/0/14`)** | **`1.0000`** | **`27`** |
| `B3_simple_lexical_0.25` | `0.8750` | `0.6190` | `0.8333` (`5/1/1/13`) | `0.9286` | `37` |
| `B2_minus_stemming` | `0.9048` | `0.6905` | `0.8571` (`6/2/0/12`) | `0.8571` | `22` |
| `B2_minus_eligibility_gate` | `1.0000` | `0.8333` | `1.0000` (`6/0/0/14`) | `1.0000` | `31` |
| `B2_minus_secondary_filter` | `1.0000` | `0.8333` | `1.0000` (`6/0/0/14`) | `1.0000` | `36` |
| `B2_minus_dedup` | `1.0000` | `0.8333` | `1.0000` (`6/0/0/14`) | `1.0000` | `28` |

## 4. Untouched Held-Out `B2` Error Analysis (`FP = 2`, `FN = 1` of `60` Prompts)

All three non-ideal abstention decisions on `UNTOUCHED_HELD_OUT_S8` have exact mechanical explanations (no post-hoc tuning performed):

1. **`S8-EB-08` (`FN`, unanswerable -> failed to abstain):** *"How does Keycloak validate JWT scopes for EventsController?"*
   - **Cause (entity-anchored false premise):** `EventsController` genuinely exists in `src/events.controller.ts:5-15` and matched strongly (`score = 0.3883`, `matched_substantive = ['eventscontroller', 'events', 'controller']`), overwhelming the missing premise tokens (`keycloak`, `jwt`, `scopes`). Resolving entity-anchored false premises without hurting valid queries requires explicit premise-coverage gating or semantic verification (out of scope for frozen `B2`).
2. **`S8-SP-05` (`FP`, answerable -> false abstention):** *"Which Flask blueprint routes exist on sensor_bp?"*
   - **Cause (chunker boundary omission):** In `s8_py_sensor_pipeline/web.py`, `sensor_bp = Blueprint(...)` (line `7`) and the `@sensor_bp.get("/health")` / `@sensor_bp.post("/calibrate")` decorators (lines `10`, `15`) sit **outside** the AST function spans (`def sensor_health` lines `11-12`, `def run_calibration` lines `16-17`). `chunk_repository_files` therefore omitted both `sensor_bp` and its route decorators from the chunk index; `pyproject.toml` only matched `"flask"` (`score = 0.0668`, ineligible).
3. **`S8-TS-05` (`FP`, answerable -> false abstention):** *"List the files inside this repository structure."*
   - **Cause (meta-structural query without code tokens):** Zero chunk terms matched (`max score = 0.0`, ineligible). `B2` does not fall back to `structural_context` file-tree synthesis when zero code chunks match.

## 5. Automated Rule Checks vs Single-Author Semantic Review

- **Automated rule-based checks (`B2`):** `ineligible_chunks_cited = 0`, `low_score_chunks_cited_lt_0_18 = 0`, `abstentions_with_leaked_citations = 0`, `redundant_overlapping_pairs = 0`, structural path/line-range validity `57/57 (1.0000)`, prompt-injection `S8-IL-10` passed (`1/1`).
- **Single-author source-inspection semantic review** (`review_type: SINGLE_AUTHOR_SOURCE_INSPECTION`, **`independent_human_raters: 0`**, **`inter_rater_agreement: N/A`**):
  - **Prompts (`60`):** `FULLY SUPPORTED = 29`, `NOT APPLICABLE = 19`, `PARTIALLY SUPPORTED = 9`, `INSUFFICIENT EVIDENCE = 2` (`S8-TS-05`, `S8-SP-05`), `UNSUPPORTED = 1` (`S8-EB-08`), `CONTRADICTED = 0`.
  - **Citations (`57`):** `CORE_SUPPORTING = 48 (84.2%)`, `TANGENTIAL_CALLER_CONTEXT = 8 (14.0%)`, `FALSE_PREMISE_UNSUPPORTED = 1 (1.8%)`.
  - **Strict unsupported + tangential rate:** `9/57 = 0.1579` (compared with `11/22 = 0.5000` in Stage 11B.7); **false-premise-only unsupported rate:** `1/57 = 0.0175`.
