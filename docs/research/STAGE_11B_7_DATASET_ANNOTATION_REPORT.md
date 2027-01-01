# Stage 11B.7 — Dataset & Ground-Truth Annotation Report

- **Date:** `2027-01-01` · **Registry:** [`DATASET_REGISTRY_V3.json`](./DATASET_REGISTRY_V3.json) (`v1.0.0` & `v2.0.0` preserved untouched)
- **Raw Audit Artifact:** [`evidence/stage-11b7-2027-01-01/dataset_audit_v3.json`](./evidence/stage-11b7-2027-01-01/dataset_audit_v3.json)

## 1. Preserved Historical Artifacts (Verified SHA-256)

- `DATASET_REGISTRY.json` (v1.0.0): `6443e48df0916d525d7ded25d159877e44496ad9145f3330c41c1ffa60283fc9` (**unchanged**)
- `DATASET_REGISTRY_V2.json` (v2.0.0): `2588259e35106e8f087e2521ab240ca41a3c21955e8ecd6e1e0c4fcfde951fb9` (**unchanged**)
- `stage-11b6-2027-01-01/SHA256SUMS.txt`: `8c9c8a9ce5b674752c6ea8d18094b1d066317abcb1456d0d7f0dcb0c211d7acc` (**unchanged**)

## 2. `real-public-backend-1` License Check

- Read-only `gh api repos/itzsoftwaredevops-sys/Backend-1` returned: `visibility: "public"`, `default_branch: "dev"`, **`license: null`**.
- **Decision:** Because no verified permissive license is declared in repository metadata, `real-public-backend-1` was **NOT** annotated for verified-license benchmark scoring and remains classified as `UNANNOTATED_CASE_STUDY`.

## 3. New Untouched Held-Out Split (`UNTOUCHED_HELD_OUT`, Zero Overlap)

Created/fetched **strictly after** Stage 11B.7 remediation code freeze (`git clone` avoided; tiny pinned file subsets fetched read-only via `gh api` with zero dependency installs or untrusted execution):

| Dataset ID | Source & Verified License | Pinned Revision | Subset Files | Label Count |
| :--- | :--- | :--- | :---: | :---: |
| `untouched-public-clsx-mit` | `https://github.com/lukeed/clsx` (**`MIT`**, verified from `license`) | `925494cf31bcd97d3337aacd34e659e80cae7fe2` | `4` (`license`, `package.json`, `src/index.js`, `src/lite.js`) | `2` + `2` prompts |
| `untouched-public-ms-mit` | `https://github.com/vercel/ms` (**`MIT`**, verified from `LICENSE`) | `4ff48cec099f0514c3e9bbca18706c9c21122bfb` | `4` (`LICENSE`, `package.json`, `src/index.ts`, `src/index.test.ts`) | `3` + `2` prompts |
| `untouched-ts-py-microgrid` | First-party synthetic TS + Python untouched fixture | `stage11b7:untouched_ts_py_microgrid:v1` | `7` | `9` + `4` prompts |

- **Cross-Split SHA-256 Overlap Check (`untouched_vs_prior_overlaps`):** **`[]` (`zero_overlap_verified: true`)**.
- **Diagnostic Reclassification:** Stage 11B.6 held-out repos (`heldout-py-clinical-ledger`, `heldout-ts-logistics-hub`, `heldout-js-clean-control`) are explicitly marked **`PREVIOUSLY_SEEN_DIAGNOSTIC`** (consumed during Stage 11B.7 debugging).
- **Annotator Provenance & Limitation:** Every label record carries `annotator_provenance: "single_author_independent_source_inspection"` and `adjudication_status: "single_reviewer_unadjudicated"`. **Zero** independent human reviewers or fabricated agreement scores exist. *(Note: `public_clsx_mit` and `public_ms_mit` manifests omitted `devDependencies` (`3` and `11` packages respectively) while `dependency_analyzer.py` extracts both `dependencies` and `devDependencies` — recorded honestly in the re-evaluation report rather than silently editing the manifest post-hoc.)*
