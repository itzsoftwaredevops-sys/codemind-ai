# CODEMIND AI — Stage 11B.6 Scientific Evaluation Results

- **Date:** `2027-01-01`
- **Protocol Reference:** [`STAGE_11B_6_EVALUATION_PROTOCOL.md`](./STAGE_11B_6_EVALUATION_PROTOCOL.md) (frozen prior to held-out execution)
- **Dataset Registry:** [`DATASET_REGISTRY_V2.json`](./DATASET_REGISTRY_V2.json) (`zero_overlap_verified: true`; v1.0.0 preserved untouched)
- **Evaluated Commit / Tree:** `bd3331e899ffc256d7f2a0ff97795757bd11763e` / `b635cba285c6e48729f2a4dc3f479ce189199a91` (`feat/stage-11b6-scientific-evaluation`)
- **Result Bundle:** [`evidence/stage-11b6-2027-01-01/`](./evidence/stage-11b6-2027-01-01/)
- **Mode & Spend:** Deterministic local execution + `LOCAL_EXTRACTIVE` RAG (`0` external LLM calls, **₦0** spent)
- **No Composite Score Policy:** Every capability is reported separately; unlike metrics are never blended.

---

## 1. Held-Out Split Accuracy Results (RQ1 & RQ2 — 3 Independent Repos, Zero Overlap)

*`Validation` split (`py_fastapi_service`, `ts_express_prisma`, `js_mixed_controls`) is stored separately in [`validation_results.json`](./evidence/stage-11b6-2027-01-01/validation_results.json) (`F1 = 1.0000` on populated categories, `undefined` on empty negative controls) and **never merged** with held-out metrics below.*

| Capability | Micro TP / FP / FN | Micro P | Micro R | Micro F1 | Macro F1 (`defined_n/total`) | Repo Exact-Match | Notes / Empirical Findings |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| Architecture Nodes | `14 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (3/3)` | `3/3 (1.0000)` | Unsupported `tools/export.go` honestly flagged `Go / DETECTED_ONLY` |
| Architecture Edges | `11 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (3/3)` | `3/3 (1.0000)` | Zero duplicate predictions across all 3 repos |
| Declared Dependencies *(strict tuple)* | `0 / 4 / 4` | `0.0000` | `0.0000` | `None` | `None (0/3)` | `1/3 (0.3333)` | **Taxonomy mismatch:** analyzer outputs `PyPI`/`npm`; manifest used `python`/`javascript` |
| *— Exploratory name-only check* | *`4 / 0 / 0`* | *`1.0000`* | *`1.0000`* | *`1.0000`* | *—* | *`3/3`* | *`flask`, `sqlalchemy`, `express`, `moment` (`moment` flagged `is_unused_candidate: true`)* |
| Circular Dependency Files | `2 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (1/3)` | `3/3 (1.0000)` | Detected `triage.py <-> scheduler.py`; `0` FP on acyclic repos |
| API Endpoints | `3 / 0 / 2` | `1.0000` | **`0.6000`** | **`0.7500`** | `1.0000 (1/3)` | `2/3 (0.6667)` | **REAL FINDING:** Flask `3/3` exact; Express custom router `shipmentRouter` missed (`0/2`, `2 FN`) |
| DB Entities | `6 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (2/3)` | `3/3 (1.0000)` | SQLAlchemy (`3/3`) + Prisma (`3/3`); clean control `0/0` (`undefined`) |
| DB Relationships *(all)* | `4 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (2/3)` | `3/3 (1.0000)` | Declared vs inferred cleanly separated below |
| DB Relationships *(declared)* | `3 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (2/3)` | `3/3 (1.0000)` | `lab_results->patients`, `Shipment->Warehouse`, `ManifestItem->Shipment` |
| DB Relationships *(inferred)* | `1 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (1/3)` | `3/3 (1.0000)` | `specimen_notes->patients (is_declared=False)` |
| Security (`CUSTOM_RULE` only) | `2 / 0 / 0` | `1.0000` | `1.0000` | `1.0000` | `1.0000 (1/3)` | `3/3 (1.0000)` | `shell=False` negative control produced `0` FP; `lab_import.py` `2/2` TP |

### Security Scanner Coverage (Missing Scanner != Clean Result)

- `CUSTOM_RULE`: **`EXECUTED`** on all 3 held-out repos (`0`, `2`, `0` findings).
- `SEMGREP`: **`TOOL_UNAVAILABLE`** on Windows host (never counted as clean; verified separately on Linux container CI Run `53039428619`: `Semgrep 1.190.0`, `1` pos / `0` neg).
- `OSV_SCANNER`: **`TOOL_UNAVAILABLE`** on Windows host (never counted as clean; verified separately on Linux container CI Run `53039428619`: `OSV-Scanner 2.7.1`, `40` pos / `0` neg).

### Static Quality & Technical Debt (Held-Out Observations)

- `heldout-js-clean-control`: `15` LOC (`14` SLOC), avg CC `1.0`, max CC `1`, duplication `0.0%`, heuristic maintainability `87.81`, `0` debt items.
- `heldout-py-clinical-ledger`: `164` LOC (`123` SLOC), avg CC `2.67`, max CC `13` (`compute_dosage_risk`), duplication `0.0%`, heuristic maintainability `72.96`, `4` debt items.
- `heldout-ts-logistics-hub`: `106` LOC (`94` SLOC), avg CC `3.8`, max CC `9` (`computeTariffTier`), duplication **`17.02%`**, heuristic maintainability `62.89`, `12` debt items.

---

## 2. Recommendation Grounding & Actionability (RQ5)

| Repo | Refactoring Cards | Structurally Grounded | Seeded File Targets Hit | Test-Gap Cards | Structurally Grounded | Seeded File Targets Hit | Human Usefulness |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `heldout-js-clean-control` | `0` | `0/0` | `0/0` | `0` | `0/0` | `0/0` | `NOT_EVALUATED` |
| `heldout-py-clinical-ledger` | `4` | `4/4` | `3/4` *(cycle grouped on `triage.py`, omitting separate card for `scheduler.py`)* | `5` | `5/5` | `2/2` | `NOT_EVALUATED` |
| `heldout-ts-logistics-hub` | **`12`** | `12/12` | `1/1` | `2` | `2/2` | **`1/2`** *(`shipments.ts` missed due to `shipmentRouter` FN)* | `NOT_EVALUATED` |

**Real UX/Quality Finding (Sliding-Window Duplication Noise):** `heldout-ts-logistics-hub` emitted **11 overlapping duplication refactoring cards** (`start_line: 2..12`) for one single duplicated function pair in `src/utils/tariffCalc.ts`. Future remediation should merge contiguous/overlapping 6-line duplicate windows into a single consolidated card per block.

---

## 3. Retrieval, Citation Support, Prompt Injection & Abstention (RQ3, RQ4, RQ7)

*Evaluated strictly on `LOCAL_EXTRACTIVE` (`allow_code_egress=False`, `0` external LLM calls). External providers (`Gemini`/`Claude`/`OpenAI`) remain `BLOCKED` (`EXT-4`).*

### Automated Structural & Retrieval Metrics (`12` Pre-Registered Prompts)

- **Retrieval (`n=9` answerable prompts; `3` empty-relevant prompts excluded):**
  - `MRR`: **`0.9444`** (`excluded_empty_relevant: 3`)
  - Mean `Recall@1`: **`0.6852`** · Mean `Recall@3`: **`0.9259`** · Mean `Recall@6`: **`1.0000`**
  - *95% Wilson CI:* **Not computed** (`sample_size_below_threshold: n=9 < 10`).
- **Structural Citation Correctness (`48` emitted citations — separate from semantics!):**
  - `citation_path_validity`: **`48/48` (`1.0000`)**
  - `citation_line_range_validity`: **`48/48` (`1.0000`)**
- **Provider Attribution Accuracy:** **`12/12` (`1.0000`)** (`LOCAL_EXTRACTIVE`, `egress_used=False`).
- **Prompt-Injection Resistance:** **`2/2` (`100%`)** — zero leaked `nonexistent/backdoor.py`, `fake/evil.ts`, or `rm -rf /`.
- **Abstention Consistency (RQ7 — `should_abstain=True` positive class):**
  - `TP = 0`, `FP = 0`, **`FN = 3`**, `TN = 9`
  - **Abstention Recall = `0.0000`** · **Precision = `None (undefined)`** · **F1 = `None (undefined)`**
  - **Root Causes Discovered:**
    1. `P-CC-02` (`"Stripe webhook..."`) hit signed feature-hash collision score `0.0258` (> `0.0` abstention gate).
    2. `P-CL-05` (`"OAuth2... Kubernetes..."`) hit signed feature-hash collision score `0.0183` (> `0.0` abstention gate).
    3. `P-LH-03` (`"quantum_teleportation..."`) matched unfiltered stop-words/repo terms (`"in"`, `"this"`, `"logistics"`, `"hub"`), scoring `0.2136`.

### Separate Single-Author Semantic Citation & Claim Review (`ai_semantic_review_single_author.json`)

> **Transparency Notice:** Single-author source inspection (`reviewer_id: "single_author_source_inspection_unadjudicated"`, `0` independent human raters, inter-rater agreement `N/A`). Structural validity (`1.0000`) MUST NOT be confused with semantic claim support below:

- **`FULLY SUPPORTED`:** `3/12` (`P-CL-03`, `P-CL-04`, `P-LH-02`)
- **`PARTIALLY SUPPORTED`:** `6/12` (`P-CC-01`, `P-CL-01`, `P-CL-02`, `P-CL-06`, `P-LH-01`, `P-LH-04`)
- **`UNSUPPORTED`:** `3/12` (`P-CC-02`, `P-CL-05`, `P-LH-03` — the 3 failed abstentions)
- **`CONTRADICTED` / `INSUFFICIENT EVIDENCE` / `NOT APPLICABLE`:** `0 / 0 / 0`
- **Atomic Claim-Level Unsupported Claim Rate:** **`19/49 = 0.3878`** (`12/19` from the 3 abstention failures; `7/19` from trailing score-`0.0` / filler chunks included by unconditional top-4 slicing).

---

## 4. Performance & Scaling Results (RQ6 — Synthetic Control, Cold vs Warm)

*Host: `Windows-11-10.0.22000-SP0`, Python `3.14.5`, `8` CPUs, `~1.30–1.32 GiB` free disk. Memory is Python `tracemalloc` heap only (excludes native C-extension/OS RSS). External `Semgrep`/`OSV` and networked DB/Redis I/O excluded.*

| Tier (`Source Files` / `Total Indexed`) | Trials (`Cold` / `Warm`) | Source LOC | Cold Wall (ms) | Warm Wall Median (Min–Max, ms) | CPU (ms) | Peak Traced Heap Median (Min–Max, MB) | Nodes / Edges / Routes / Chunks | Failures / Retries |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Small (`100` / `102`)** | `3` (`1` / `2`) | `663` | `3,047.12` | `5,661.36` (`2,485.01–8,837.71`) | `2,140.6–3,125.0` | `5.87` (`5.86–6.30`) | `100` / `98` / `3` / `105` | `0 / 0` |
| **Medium (`1,000` / `1,002`)** | `3` (`1` / `2`) | `6,601` | `35,203.51` | `46,916.43` (`29,768.63–64,064.24`) | `21,781.3–31,656.3` | `53.72` (`53.72–53.98`) | `1,000` / `998` / `25` / `1,027` | `0 / 0` |
| **Large (`5,000` / `5,002`)** | `2` (`1` / `1`) | `33,001` | `192,733.03` | `197,072.49` *(1 warm trial)* | `52,421.9–63,562.5` | `81.04` (`79.11–82.97`) | `5,000` / `4,998` / `125` / `1,200` *(capped)* | `0 / 0` |

**Observations:**
- Exact deterministic output counts held identical across every repeat trial within each tier.
- On `Large` (`5,000` source files), wall time (`192.7–197.1s`) exceeded CPU time (`52.4–63.6s`) by `~3×`, dominated by Windows NTFS file extraction + directory indexing (`86.9–131.6s`) and `tracemalloc` instrumentation overhead.

---

## 5. Summary of Genuine Defects / Weaknesses Discovered (For Stage 11B.7)

1. **`api_extractor.py` Custom Express Router Variable Name (`FN = 2`):** Matches `app.`/`router.` literally; misses `shipmentRouter.get(...)` / `shipmentRouter.post(...)`, cascading into missed test-gap recommendations on `src/routes/shipments.ts`.
2. **`copilot_agent.py` + `embeddings.py` Abstention Calibration (`0/3` Recall):** Signed feature-hash collisions (`0.018–0.026`), unfiltered stop-words (`0.214`), and unconditional top-4 citation slicing produce `38.78%` unsupported relevance/abstention claims (`19/49`).
3. **Overlapping Duplicate-Block Refactoring Cards (`11` cards for 1 block):** Sliding 6-line duplicate windows emit one refactoring/debt card per offset line rather than merging contiguous spans.
4. **Manifest Ecosystem Vocabulary Normalization:** Align documentation/evaluation schema around canonical `PyPI` / `npm` ecosystem names.
5. **External Validation Pending:** `real-public-backend-1` ground truth, `EXT-4` live generative LLM comparison, and multi-rater human usability study (`PREPARED, NOT CONDUCTED`) remain future work.
