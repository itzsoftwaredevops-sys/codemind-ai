# Ground-Truth Correction Log (Stage 11B.8)

- **Date:** `2027-01-01`
- **Historical Preservation Policy:** `DATASET_REGISTRY.json` (v1.0.0), `DATASET_REGISTRY_V2.json` (v2.0.0), `DATASET_REGISTRY_V3.json` (v3.0.0), and Stage 11B.6 / 11B.7 evidence bundles are **100% preserved untouched**.

| Entry | Original (Stage 11B.7) | Corrected (v4.0.0 Post-Hoc Diagnostic) | Root Cause | Evidence Status |
| :--- | :---: | :---: | :--- | :--- |
| `untouched-public-clsx-mit` | `0` expected (`0/3/0`) | `3` `devDependencies` (`esm`, `terser`, `uvu`) -> `3/0/0` | Annotator recorded `dependencies` only; omitted `devDependencies` while `dependency_analyzer.py` extracts both | **`POST_HOC_DIAGNOSTIC`** (NOT fresh held-out) |
| `untouched-public-ms-mit` | `0` expected (`0/11/0`) | `11` `devDependencies` (`@arethetypeswrong/cli`..`typescript`) -> `11/0/0` | Annotator recorded `dependencies` only; omitted `devDependencies` while `dependency_analyzer.py` extracts both | **`POST_HOC_DIAGNOSTIC`** (NOT fresh held-out) |
| Stage 11B.7 aggregate `declared_dependencies` | `4/14/0` (`P=0.2222, R=1.0, F1=0.3636`) | **`18/0/0`** (`P=1.0, R=1.0, F1=1.0`) *(post-hoc only)* | Both original and corrected values retained side-by-side in `DATASET_REGISTRY_V4.json` | **`POST_HOC_DIAGNOSTIC`** |
