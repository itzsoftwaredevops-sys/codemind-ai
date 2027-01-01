# Stage 11B.8 — Dataset & Immutability Audit

- **Date:** `2027-01-01` · **Registry:** [`DATASET_REGISTRY_V4.json`](./DATASET_REGISTRY_V4.json) (`schema_version: 4.0.0`)
- **Audit Evidence:** [`evidence/stage-11b8-2027-01-01/dataset_audit_v4.json`](./evidence/stage-11b8-2027-01-01/dataset_audit_v4.json)

---

## 1. Preserved Immutable Artifact Checksums

All historical registries, evidence bundles, and blank worksheets remain **byte-for-byte unchanged**:

| Artifact | Verified SHA-256 | Status |
| :--- | :--- | :--- |
| `docs/research/DATASET_REGISTRY.json` (`v1.0.0`) | `6443e48df0916d525d7ded25d159877e44496ad9145f3330c41c1ffa60283fc9` | **PRESERVED** |
| `docs/research/DATASET_REGISTRY_V2.json` (`v2.0.0`) | `2588259e35106e8f087e2521ab240ca41a3c21955e8ecd6e1e0c4fcfde951fb9` | **PRESERVED** |
| `docs/research/DATASET_REGISTRY_V3.json` (`v3.0.0`) | `0998dfdfc4f77e536744989be0c2c49b2d06778950f7d01b05a2829d378d77df` | **PRESERVED** |
| `docs/research/evidence/stage-11b6-2027-01-01/SHA256SUMS.txt` | `8c9c8a9ce5b674752c6ea8d18094b1d066317abcb1456d0d7f0dcb0c211d7acc` | **PRESERVED** (`8/8`) |
| `docs/research/evidence/stage-11b7-2027-01-01/SHA256SUMS.txt` | `cb453c79fa2a104eec9e4d1ca101b0dc3354a4e1ec0ec918d9099f819d05e3a0` | **PRESERVED** (`8/8`) |
| `docs/research/CITATION_REVIEW_WORKSHEET.csv` | `aa05076cc03ab4973e910c337aee57c4d1cf688c1d95ec3af51b025aa95074ce` | **PRESERVED** (header-only) |

## 2. Dependency Ground-Truth Reconciliation (`POST_HOC_DIAGNOSTIC`)

Stage 11B.7 reported `4 TP / 14 FP / 0 FN (F1 = 0.3636)` for `declared_dependencies` across `clsx`, `ms`, and `microgrid`. Auditing the manifests against `dependency_analyzer.py` (which extracts both `dependencies` as `DIRECT` and `devDependencies` as `DEV`, while leaving `peerDependencies`/`optionalDependencies` out of scope) confirmed:

- `untouched-public-clsx-mit` (`lukeed/clsx` @ `925494cf`): `0` `dependencies`, **`3` `devDependencies`** (`esm`, `terser`, `uvu`) omitted from Stage 11B.7 manifest -> post-hoc reconciled **`3 TP / 0 FP / 0 FN`**.
- `untouched-public-ms-mit` (`vercel/ms` @ `4ff48cec`): `0` `dependencies`, **`11` `devDependencies`** omitted from Stage 11B.7 manifest -> post-hoc reconciled **`11 TP / 0 FP / 0 FN`**.
- `untouched-ts-py-microgrid`: unchanged **`4 TP / 0 FP / 0 FN`**.
- Full audit: [`DEPENDENCY_ANNOTATION_AUDIT.md`](./DEPENDENCY_ANNOTATION_AUDIT.md) and [`GROUND_TRUTH_CORRECTION_LOG.md`](./GROUND_TRUTH_CORRECTION_LOG.md). All historical Stage 11B.7 records remain unmodified.

## 3. Fresh `UNTOUCHED_HELD_OUT_S8` Corpus (`6` Repos, `25` Files, `60` Prompts)

| Dataset ID | Language / Framework | Files | Prompts (`Ans / Unans / Amb`) | `package.json` Scope (`dep/dev/peer/opt/ws`) | Origin |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `s8-py-library-circulation` | Python (`FastAPI + SQLAlchemy`) | `4` | `10` (`5 / 3 / 2`) | N/A (`requirements.txt`) | First-party fixture |
| `s8-ts-fleet-telemetry` | TypeScript (`Express + Prisma`) | `5` | `10` (`5 / 3 / 2`) | `1 / 2 / 0 / 0 / 0` | First-party fixture |
| `s8-js-invoice-ledger` | JavaScript (`Express CJS`) | `4` | `10` (`5 / 3 / 2`) | `1 / 1 / 0 / 0 / 0` | First-party fixture |
| `s8-py-sensor-pipeline` | Python + SQL (`Flask Blueprint + DDL`) | `5` | `10` (`5 / 4 / 1`) | N/A (`pyproject.toml`) | First-party fixture |
| `s8-ts-event-broker` | TypeScript (`NestJS`) | `4` | `10` (`5 / 3 / 2`) | `1 / 1 / 0 / 0 / 0` | First-party fixture |
| `s8-js-text-sanitize` | JavaScript (ES Modules, clean) | `3` | `10` (`5 / 4 / 1`) | `0 / 1 / 0 / 0 / 0` | First-party fallback (see §4) |
| **Total** | **Python, TypeScript, JavaScript, SQL** | **`25`** | **`60` (`30 / 20 / 10`)** | Explicit on all `package.json` repos | `6` first-party fixtures |

`real-public-backend-1` (`36dbce05`) remains `UNANNOTATED_CASE_STUDY` because GitHub API returned `license: null`.

## 4. Honest Disclosures (Public Repo Fallback & Boilerplate Overlap)

1. **Public GitHub repository download fallback:** An initial attempt to fetch a third external MIT-licensed utility repository failed on the workstation network: `pillarjs/escape-html` returned HTTP `404` via GitHub API, and `lukeed/mri` (MIT @ `62b9ce4f`) timed out downloading `src/index.js` (`TLS handshake timeout` via both `gh api` and `raw.githubusercontent.com`). The partial download directory was deleted and replaced with the local clean zero-runtime-dependency ES module fixture `s8_js_text_sanitize` (with `prettier` in `devDependencies`) to preserve the planned `6`-repo / `60`-prompt count without weakening controls or blocking offline reproducibility. Consequently, **all `6/6` `UNTOUCHED_HELD_OUT_S8` repositories are first-party fixtures** (disclosed as an external-validity threat).
2. **Boilerplate file SHA-256 overlap (`zero_file_sha256_overlap_verified: false`):** Automated audit flagged **`1/25`** file SHA-256 collision:
   - `s8-py-library-circulation/requirements.txt` (`402dd3b49207cf62a01e79e2f8f058869cdc0fb7b4de29183f0f696fc9c91809`) is byte-identical to `untouched_ts_py_microgrid/requirements.txt` because both contain the exact 2-line boilerplate `'fastapi>=0.115.0\nsqlalchemy>=2.0.30\n'`.
   - **Zero source-code, schema, or `package.json` files overlap (`0/24` remaining files; `24/25` unique files overall).**
   - **Zero prompt overlaps (`zero_prompt_overlap_verified: true`, Jaccard `>= 0.70` check returned `[]`).**
   - `tests/benchmarks/stage_11b8_untouched/` was **not altered** after evaluation so evidence matches the exact executed corpus.
