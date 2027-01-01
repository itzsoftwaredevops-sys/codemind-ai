# Dependency Annotation Audit (`package.json` Scope & `devDependencies` Reconciliation)

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b8-evidence-grounding`
- **Analyzer Scope (`dependency_analyzer.py`):** Extracts both `dependencies` (`DIRECT`) and `devDependencies` (`DEV`) from `package.json`. `peerDependencies` and `optionalDependencies` are currently **out of scope** (not extracted).

## 1. Audited Stage 11B.7 Manifests (Post-Hoc Diagnostic Verification)

| Dataset | `dependencies` | `devDependencies` | `peerDependencies` | `optionalDependencies` | Stage 11B.7 Manifest | Analyzer Output | Reconciled Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `untouched-public-clsx-mit` (`lukeed/clsx` @ `925494cf`) | `0` | **`3`** (`esm`, `terser`, `uvu`) | `0` | `0` | `0` *(omitted devDeps)* | `3` | All `3` analyzer predictions verified exact in `package.json` (`0` real FP) |
| `untouched-public-ms-mit` (`vercel/ms` @ `4ff48cec`) | `0` | **`11`** (`@arethetypeswrong/cli`, `@biomejs/biome`, `@edge-runtime/jest-environment`, `@jest/globals`, `@types/node`, `husky`, `jest`, `lint-staged`, `ts-jest`, `tsdown`, `typescript`) | `0` | `0` | `0` *(omitted devDeps)* | `11` | All `11` analyzer predictions verified exact in `package.json` (`0` real FP) |
| `untouched-ts-py-microgrid` | `2` (`express`, `dayjs`) | `0` | `0` | `0` | `2` (`+2` PyPI = `4`) | `2` (`+2` PyPI = `4`) | Exact match (`4/4`) |

## 2. Classification Rule Going Forward (`DATASET_REGISTRY_V4.json`)

- Every new `package.json` manifest MUST explicitly distinguish: `dependencies`, `devDependencies`, `peerDependencies`, `optionalDependencies`, and `workspace_dependencies`.
- Only categories inside analyzer scope (`dependencies` + `devDependencies`) enter default `expected_declared_dependencies` scoring; `peerDependencies`/`optionalDependencies` are recorded as metadata with `in_analyzer_scope: false`.
