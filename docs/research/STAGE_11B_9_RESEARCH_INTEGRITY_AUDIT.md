# Stage 11B.9 — Research Integrity Audit (Stages 11B.6–11B.8)

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b9-reliability-consolidation` · **Base:** `e2001553a150b0a34629256f325fed40321faa10`
- **Auditor Role:** Agent-assisted deterministic & source-inspection audit (**`0` independent human raters, `inter_rater_agreement: N/A`**)
- **Historical Bundles Checked (Unmodified):** `stage-11b6-2027-01-01`, `stage-11b7-2027-01-01`, `stage-11b8-2027-01-01`

---

## 1. Integrity Verification Summary

1. **Checksum Preservation:** All historical registries (`v1.0.0`, `v2.0.0`, `v3.0.0`), evidence bundles (`stage-11b6`, `stage-11b7`, `stage-11b8` `515e9515708a1d2978c89dcb92fece914db269e049f4e07a3d475561e86e2527`), frozen `B2` source files (`embeddings.py`, `copilot_agent.py`), and `academic-baseline-v1.0.0-rc.2` (`5` items) match recorded SHA-256 hashes byte-for-byte.
2. **Independent Arithmetic Recomputation:** `scripts/reconcile_stage11b6_11b8_metrics.py` recomputed P, R, F1, MRR, Recall@1/3/6, confusion matrices, coverage, citation volume, redundancy, and latency statistics directly from raw JSON records in `stage-11b8-2027-01-01/untouched_comparative_results.json` with **`TOTAL_ARITHMETIC_DISCREPANCIES = 0`**.
3. **Prose-vs-JSON Discrepancy Caught (Latency Only):** Stage 11B.8 Markdown reports (`STAGE_11B_8_COMPARATIVE_RESULTS.md`, `CODEMIND_RESEARCH_LOG.md`) quoted **first-run** wall-clock latencies (`B2` median `35.03 ms`, `p95 = 56.77 ms`, `mean = 35.83 ms`), whereas the **committed** `untouched_comparative_results.json` (regenerated after wrapping `E501` lines in `evaluate_stage_11b8.py` so `bundle_manifest.json` matched committed scripts) recorded higher workstation-load latencies (`B0` median `41.52 ms`, `B1` `45.96 ms`, `B2` **`46.11 ms` / `p95 = 79.69 ms` / `mean = 49.32 ms`**, `B3` `0.69 ms`). **Zero non-latency metrics differed.** Historical Stage 11B.8 files are intentionally left unmodified; this discrepancy is formally recorded here.
4. **Target Reconciliation Gap Caught:** Stage 11B.8's automated `phase_i_automated_targets_b2` reported **`6/6 MET`**, using `coverage >= 0.85` (softer than the original proposed `>= 0.90`) and omitting `unsupported factual claim rate <= 10%` and `provider attribution accuracy = 100%` from the automated dictionary. Full reconciliation appears in [`STAGE_11B_9_METRIC_RECONCILIATION.md`](./STAGE_11B_9_METRIC_RECONCILIATION.md).
5. **Non-Human Review Disclosure:** Every semantic label across Stages 11B.6–11B.8 was produced by single-author/agent-assisted source inspection (`0` independent human raters, `inter_rater_agreement: N/A`). Do **not** cite these figures as inter-rater-validated human evaluations.
6. **Dataset Limitations Preserved Honestly:**
   - Stage 11B.7 `declared_dependencies` raw strict result (`4 TP / 14 FP / 0 FN`, `F1 = 0.3636`) remains preserved alongside post-hoc `devDependencies` reconciliation (`18/0/0`).
   - Stage 11B.8 `UNTOUCHED_HELD_OUT_S8` contains `6/6` first-party fixtures (`pillarjs/escape-html` `404` & `lukeed/mri` timeout fallback) and `1/25` boilerplate `requirements.txt` SHA-256 collision (`0/24` other files, `0/60` prompts).
   - Stage 11B.8 `S8` prompts are now **CONSUMED** diagnostic examples (`CONSUMED_DIAGNOSTIC_S8` in `DATASET_REGISTRY_V5.json`) and must never be reused as untouched confirmation.
