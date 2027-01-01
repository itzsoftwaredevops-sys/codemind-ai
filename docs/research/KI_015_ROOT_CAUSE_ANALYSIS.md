# `KI-015` — Root Cause Analysis (`U-CLSX-02`, `U-MS-02`, `P-CL-04`)

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b8-evidence-grounding`
- **Source Baseline Traced:** Stage 11B.7 Commit `2200a3f` (`embeddings.py`, `copilot_agent.py`)
- **Classification:** All 3 cases below are **consumed diagnostic examples** (never reported as untouched held-out evidence in Stage 11B.8).

---

## 1. Per-Case Retrieval & Scoring Traces (Verbatim Stage 11B.7 Output)

### Case 1 — `U-CLSX-02` (`public_clsx_mit` — Unanswerable, Missed Abstention `FN`)
- **Original question:** `"Which GraphQL subscription resolver manages Redis pubsub channels in clsx?"`
- **Expected behavior:** `should_abstain=True`, `expected_files=[]`, `citations=[]`.
- **All tokens:** `['which', 'graphql', 'graph', 'ql', 'subscription', 'resolver', 'manages', 'redis', 'pubsub', 'channels', 'in', 'clsx']`
- **Informative (content) tokens (`10`):** `['graphql', 'graph', 'ql', 'subscription', 'resolver', 'manages', 'redis', 'pubsub', 'channels', 'clsx']`
- **Top-4 retrieved chunks:**
  1. `src/lite.js:1-11` (`sym=clsx`): `cos=0.029`, `lex=0.10` (`matched=['clsx']`), `path_match=['clsx']`, **`boost=+0.15`**, **`final=0.2038`**
  2. `src/index.js:30-41` (`sym=clsx`): `cos=0.0268`, `lex=0.10` (`matched=['clsx']`), `path_match=['clsx']`, **`boost=+0.15`**, **`final=0.2024`**
  3. `package.json:1-60`: `cos=0.1011`, `lex=0.10` (`matched=['clsx']`), `path_match=[]`, `boost=0.0`, `final=0.0503` (manifest `×0.5`)
  4. `license:1-9`: `cos=-0.0772`, `lex=0.0`, `matched=[]`, `final=0.0`
- **Acceptance decision:** `did_abstain=False` (`0.2038 >= MIN_EVIDENCE_SCORE=0.18`).
- **Generated response:** Emitted `2` citations (`src/lite.js:1-11`, `src/index.js:30-41`) answering a GraphQL/Redis question with a CSS `className` utility.
- **Missing evidence:** Zero matches on `graphql`, `subscription`, `resolver`, `redis`, `pubsub`, or `channels`.

### Case 2 — `U-MS-02` (`public_ms_mit` — Unanswerable, Missed Abstention `FN`)
- **Original question:** `"Which PostgreSQL migration script creates the billing ledger tables in ms?"`
- **Expected behavior:** `should_abstain=True`, `expected_files=[]`, `citations=[]`.
- **All tokens:** `['which', 'postgresql', 'postgre', 'sql', 'migration', 'script', 'creates', 'the', 'billing', 'ledger', 'tables', 'in', 'ms']`
- **Informative (content) tokens (`10`):** `['postgresql', 'postgre', 'sql', 'migration', 'script', 'creates', 'billing', 'ledger', 'tables', 'ms']`
- **Top-4 retrieved chunks:**
  1. `src/index.ts:50-62` (`sym=ms`): `cos=0.0532`, `lex=0.10` (`matched=['ms']`), `path_match=['ms']`, **`boost=+0.15`**, **`final=0.2196`**
  2. `src/index.ts:192-216` (`sym=fmtLong`): `cos=0.1719`, `lex=0.10` (`matched=['ms']`), `path_match=[]`, `boost=0.0`, `final=0.1467`
  3. `src/index.ts:225-231` (`sym=format`): `cos=0.1702`, `lex=0.10` (`matched=['ms']`), `path_match=[]`, `boost=0.0`, `final=0.1456`
  4. `src/index.ts:163-187` (`sym=fmtShort`): `cos=0.1555`, `lex=0.10` (`matched=['ms']`), `path_match=[]`, `boost=0.0`, `final=0.1361`
- **Acceptance decision:** `did_abstain=False` (`0.2196 >= 0.18`).
- **Generated response:** Emitted `4` citations inside `src/index.ts` (all `>= 0.12`) answering a PostgreSQL billing migration question with millisecond formatting helpers.
- **Missing evidence:** Zero matches on `postgresql`, `sql`, `migration`, `script`, `creates`, `billing`, `ledger`, or `tables`.

### Case 3 — `P-CL-04` (`heldout_py_clinical_ledger` — Answerable/Ambiguous, False Abstention `FP`)
- **Original question:** `"Which model stores clinical notes and is its relationship enforced?"`
- **Expected behavior:** `should_abstain=False`, `expected_files=['src/models.py']`.
- **All tokens:** `['which', 'model', 'stores', 'clinical', 'notes', 'and', 'is', 'its', 'relationship', 'enforced']`
- **Informative (content) tokens (`5`):** `['model', 'clinical', 'notes', 'relationship', 'enforced']`
- **Top-4 retrieved chunks:**
  1. `src/app.py:13-15` (`sym=list_patients`): `cos=0.07`, `lex=0.20` (`matched=['model']`), `path_match=[]`, `boost=0.0`, `final=0.1155`
  2. `tools/export.go:1-8`: `cos=0.0172`, `lex=0.20` (`matched=['clinical']`), `path_match=[]`, `boost=0.0`, `final=0.0812`
  3. `src/models.py:24-29` (`sym=SpecimenNote`): `cos=0.0`, `lex=0.20` (`matched=['notes']`), `path_match=[]`, `boost=0.0`, **`final=0.0700`**
  4. `requirements.txt:1-2`: `cos=0.0`, `lex=0.0`, `matched=[]`, `final=0.0`
- **Acceptance decision:** `did_abstain=True` (max `0.1155 < 0.18`).
- **Root failure:** `src/models.py:24-29` (`SpecimenNote`) actually contained **both** `model` (singular of `models.py`) **and** `note`/`notes` (singular/plural of `SpecimenNote` & `note_text`), **but** exact un-stemmed token matching missed `model <-> models` and `notes <-> note`! Because `0` path match fired, `final` was only `0.0700` and it ranked #3 behind `list_patients` and `export.go`.

---

## 2. Root Causes Identified

1. **Unconditional `path_boost = +0.15` before evidence eligibility (`U-CLSX-02`, `U-MS-02`):** A single match on the repository/package name (`clsx`, `ms`) added `+0.15` to a `0.05`–`0.07` score, unilaterally crossing `MIN_EVIDENCE_SCORE=0.18` even though `9/10` (`90%`) of the query's actual technical terms were absent.
2. **Conflating ranking with eligibility & missing corpus IDF (`U-MS-02`):** In `public_ms_mit`, the token `ms` appears in nearly every chunk (`df ≈ N`); without IDF weighting and multi-token/overlap eligibility, high-frequency generic/repo-name tokens inflated unrelated chunks (`0.1361`–`0.2196`).
3. **Zero singular/plural morphology normalization (`P-CL-04`):** Exact token equality failed to link `model <-> models`, `note <-> notes`, `route <-> routes`, and `endpoint <-> endpoints`, starving legitimate file/symbol matches.
4. **No secondary-citation dominance filter or chunk deduplication (`U-MS-02`, `U-MG-01`):** Weak trailing chunks contributing zero new matched substantive tokens were cited up to the `top-4` cap, inflating unsupported relevance claims.
5. **Overly narrow binary output state:** Stage 11B.7 only offered `sufficient` vs `insufficient`, with no explicit `PARTIAL_EVIDENCE` state disclosing unmatched query terms when only part of a question is backed by the repository.
