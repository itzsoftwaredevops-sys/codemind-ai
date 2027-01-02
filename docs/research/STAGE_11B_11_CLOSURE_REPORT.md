# Stage 11B.11 — Closure Report

- **Project:** CODEMIND AI · **Owner:** Abdulganiyyu Mustapha Muhammad (B.Sc. Software Engineering, Federal University Dutse, Nigeria)
- **Date:** `2027-01-02`
- **Branch:** `feat/stage-11b11-real-world-grounding` (branched from preserved Stage 11B.10 `50a03921f68c8388d1267dc2780ff377cda0b127` + `--no-ff` merge of `origin/main` PR #4 `45cac9b49f15e8680e416792b1f7fd7122ec4b42` at `191adc6dba4bae9100e7b5760c4c935d144324eb`)
- **Authorized Expenditure:** **₦0** · **Deployment:** **PAUSED** · **External LLMs:** **0 calls** · **Participant Recruitment:** **0 (`PREPARED — NOT CONDUCTED`)**

## Summary of Deliverables

1. **Stage 11B.10 Preservation (`4` logical commits on `research/stage-11b10-independent-validation`):** `de8a82d` (`real-world eval`), `b5dfa03` (`FUD study & human review`), `b02a9de` (`study analysis toolkit`), `50a0392` (`findings & living docs`).
2. **KI-015 Forensic Root-Cause Analysis:** [`KI_015_REAL_WORLD_ROOT_CAUSE_ANALYSIS.md`](./KI_015_REAL_WORLD_ROOT_CAUSE_ANALYSIS.md), [`STAGE_11B_11_ROOT_CAUSE_ANALYSIS.md`](./STAGE_11B_11_ROOT_CAUSE_ANALYSIS.md).
3. **Frozen `B5` Evidence-Grounded Copilot (`555e4ef55482bd7d82a92e5d52554bac792a9bfcbbe3ec32f6427c1ecab45cec`):** Exact-match technical proper nouns (`MongoDB`/`OpenTelemetry` split bugs eliminated), non-destructive generic vocabulary tagging, 8-way `classify_source_type` with aspect-aware weights, BM25 + repo-IDF ranking, implementation-scoped false-premise rejection, `AMBIGUOUS_QUERY` / `UNSUPPORTED_CAPABILITY` handling.
4. **Dependency Intelligence Expansion:** `Pipfile`, `Pipfile.lock`, PEP 621 + extras, Poetry groups/optional, `poetry.lock`, `uv.lock`, `requirements*.txt`/`requirements/*.txt`, provenance-preserving dedup (`flask-realworld` consumed diagnostic `0 -> 45` deps; untouched `S11` direct runtime `36/36`).
5. **Entry-Point Intelligence:** `entrypoint_analyzer.py` (7 categories, skips examples/tests `package.json` promotion; `RW-MB-03` & `RW-PK-02` fixed; untouched `S11` top-3 **`4/8`**, JS `4/4`, Python libraries `0/4` honestly disclosed).
6. **Fresh Untouched 8-Repo Evaluation (`n=80` prompts, `n=64` core binary):**
   - `B3` Lexical (`0.25`): `Abst F1=0.4517` (`7/0/17/40`), `Cov=1.0`, `MRR=0.54`, `R@1=0.40`, `Redund=51`.
   - `B4` Verbatim (`28a4fbb7`): `Abst F1=0.5455` (`9/0/15/40`), `Cov=1.0`, `FP=2/16`, `Meta=4/8`, `Cites=265/265`.
   - **`B5` Frozen:** **`Abst F1=1.0000` (`24/0/0/40`)**, **`Cov=1.0` (`40/40`)**, **`FP=16/16`**, **`Meta=7/8`**, **`MRR=0.86`, `R@1/3/6=0.80/0.90/0.975`**, **`Cites=166/166` (`0` redund.)**, **`Partial=7/8` (`1` abstain, `0` false `SUFFICIENT`)**, **`Ambiguous=8/8`**, `ProvAcc=1.0`, peak tracemalloc `51.56 MB`.
   - **Evidence Bundle:** [`docs/research/evidence/stage-11b11-2027-01-02/`](./evidence/stage-11b11-2027-01-02/) (`24` files, `SHA256SUMS.txt`: `5c1e8f69e831dab8b93d30056ae5dbc0b64d55d66eb511c414f886b69573a247`) + `DATASET_REGISTRY_V6.json`.
7. **Governance & Security:** `18/18` FUD study docs audited (`0` issues) + [`OWNER_SUPERVISOR_SUBMISSION_ACTION_SHEET.md`](./usability/fud_study_package/OWNER_SUPERVISOR_SUBMISSION_ACTION_SHEET.md); `KI-013` re-checked `2027-01-02` (unpatched, expires `2027-01-30`, NOT auto-renewed); `pnpm audit --prod` & full = `0/0`; `SECRET_HITS = []`.
8. **Disclosed Limitations:** No independent human raters (`0`, `inter_rater_agreement: N/A`), PEP 735 `[dependency-groups]` not parsed, Python importable library entrypoints `0/4` top-3, `RW11-AS-03` metadata picked `scripts/*.py`, `RW11-MG-09` partial conservatively abstained, `9` standardized metadata/dep question string repeats across repos, `B4` MRR/Recall not logged in script, heavy Windows `next build`/Playwright deferred to Linux CI due to `85.2 MB` free RAM.

## Pull Request & Next Owner Actions

- **PR Policy:** Open one PR targeting `main` from `feat/stage-11b11-real-world-grounding`. Do **NOT** merge automatically.
- **Next Actions:** Review fresh PR CI results, review PR diff & limitations, submit FUD study package to academic supervisor before any participant contact, and reassess `KI-013` before **`2027-01-30`**.

## Post-CI `B5.1` Structural Listing Fix (Frozen `B5` Evidence Preserved Untouched)

- PR #5 CI Run `53259599698` (`8c9e4d5`) passed `Backend`, `Frontend`, and both `Infra & Scanner` jobs (`53259599656`, `4/5` total) and caught a genuine product regression in `Production Smoke & Playwright E2E` (`164935757288`): `"Which endpoints and database models exist in this repository?"` was classified as `CODE_BEHAVIOR` and abstained (`non_generic_concepts=['database', 'exist']`).
- **Narrowly Scoped Fix (`B5.1`):** Added `"exist"`/`"exists"` to `_ENGLISH_STOP_WORDS`, extended `_REPO_LISTING_PHRASE_RE` for general structural endpoint/route/model/table listings (only when `not has_specific_code_premise`), and surfaced persisted `api_endpoints`/`database_entities` summary bullets inside `_build_metadata_response`.
- **Scientific Integrity:** Frozen `B5_CONFIGURATION_MANIFEST.json` (`555e4ef55482bd7d82a92e5d52554bac792a9bfcbbe3ec32f6427c1ecab45cec`) and the `stage-11b11-2027-01-02/` evidence bundle (`5c1e8f69...`) remain **100% untouched**; the Stage 11B.11 8-repo evaluation reflects frozen `B5` (`41f8b5c`).
