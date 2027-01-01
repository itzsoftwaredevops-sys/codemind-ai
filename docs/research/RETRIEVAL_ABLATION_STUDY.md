# Retrieval Comparative Ablation Study (Development & Consumed Diagnostic Prompts)

- **Date:** `2027-01-01` · **Frozen Manifest:** [`RETRIEVAL_CONFIGURATION_MANIFEST.json`](./RETRIEVAL_CONFIGURATION_MANIFEST.json) (`SHA-256: 68f0a926c9a06aa46f6abc1be8a86fde7697ada902e91413bb49bc5aed12800f`)
- **Dataset Scope:** `20` **consumed diagnostic prompts** (`12` Stage 11B.6 + `8` Stage 11B.7). **NOT** an untouched held-out test — the fresh `6`-repo / `60`-prompt untouched split is evaluated separately in Phase H after freezing this configuration.
- **Exact Historical Recovery:** `B0` recovered verbatim from Git `bd3331e899ffc256d7f2a0ff97795757bd11763e`; `B1` recovered verbatim from Git `2200a3f`.

| Configuration | MRR | Recall@1 | Abstention P | Abstention R | Abstention F1 | `TP/FP/FN/TN` | Answer Coverage | Total Citations |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B0_stage11b6_exact`** | `0.9643` | `0.7619` | `None` | `0.0000` | `None` | `0/0/6/14` | `1.0000` | `80` |
| **`B1_stage11b7_exact`** | `0.9524` | `0.7619` | `0.8000` | `0.6667` | `0.7273` | `4/1/2/13` | `0.9286` | `48` |
| **`B2_stage11b8_full` (Frozen)** | **`1.0000`** | **`0.8333`** | **`1.0000`** | **`1.0000`** | **`1.0000`** | **`6/0/0/14`** | **`1.0000`** | **`27`** |
| **`B3_simple_lexical_0.25`** | `0.8750` | `0.6190` | `0.8333` | `0.8333` | `0.8333` | `5/1/1/13` | `0.9286` | `37` |
| `B2_minus_stemming` | `0.9048` | `0.6905` | `0.7500` | `1.0000` | `0.8571` | `6/2/0/12` | `0.8571` | `22` |
| `B2_minus_repo_meta_filter` | `1.0000` | `0.8333` | `1.0000` | `1.0000` | `1.0000` | `6/0/0/14` | `1.0000` | `27` |
| `B2_minus_gated_path_boost` | `1.0000` | `0.8333` | `1.0000` | `1.0000` | `1.0000` | `6/0/0/14` | `1.0000` | `27` |
| `B2_minus_eligibility_gate` | `1.0000` | `0.8333` | `1.0000` | `1.0000` | `1.0000` | `6/0/0/14` | `1.0000` | `31` |
| `B2_minus_secondary_filter` | `1.0000` | `0.8333` | `1.0000` | `1.0000` | `1.0000` | `6/0/0/14` | `1.0000` | `36` |
| `B2_minus_dedup` | `1.0000` | `0.8333` | `1.0000` | `1.0000` | `1.0000` | `6/0/0/14` | `1.0000` | `28` |

## Key Ablation Findings

1. **Plural stemming is essential for recall & coverage:** Removing stemming (`B2_minus_stemming`) dropped `MRR` (`1.0000 -> 0.9048`), `Recall@1` (`0.8333 -> 0.6905`), `Abstention P` (`1.0000 -> 0.7500`), and `Answer Coverage` (`1.0000 -> 0.8571`).
2. **Secondary-citation filtering & eligibility gating cut noise without harming recall:** Removing `secondary_filter` inflated citations by `+33%` (`27 -> 36`); removing `eligibility_gate` added `+4` citations (`27 -> 31`); removing `dedup` added `+1` overlapping span (`27 -> 28`).
3. **Diagnostic vs Untouched Caution:** Because `B2` was designed after inspecting these `20` diagnostic prompts, the `1.0000` diagnostic score is **NOT** independent generalization evidence — the frozen configuration must be tested strictly once on the brand-new Stage 11B.8 `6`-repo / `60`-prompt untouched split.
