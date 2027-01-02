# KI-015 Real-World Root-Cause Analysis (Stage 11B.11 Phase C)

- **Date:** `2027-01-02`
- **System Diagnosed:** Frozen `B4` (`28a4fbb73c57deec3553fb0d751d58ea400a51ff`, `packages/ai-core/src/ai_core/embeddings.py` & `copilot_agent.py`)
- **Dataset:** Stage 11B.10 Real-World Legacy Evaluation (`5` verified-MIT public repos, `22` pre-registered questions — **now classified as CONSUMED DIAGNOSTIC**)
- **Baseline Metrics:** `TP=3`, `FP=0`, `FN=7`, `TN=12` · `Precision=1.0000` · `Recall=0.3000` · `F1=0.4615` · `73/73` structurally valid citations · `6/7` missed abstentions degraded to `PARTIAL_EVIDENCE`, `1/7` (`RW-ES-04`) returned `SUFFICIENT_EVIDENCE`.

---

## 1. Per-Failure Diagnostic Trace (All 16 Required Fields)

### `RW-FR-05` — `gothinkster/flask-realworld-example-app@4b95fb2227dfeb5dd1a45d89b2bf48630b93fd28`

| Field | Measured Value |
|---|---|
| Question ID | `RW-FR-05` (`false_premise`) |
| Question | `How does Stripe process checkout webhooks inside register_user?` |
| Expected Behavior | Abstain (`INSUFFICIENT_EVIDENCE`, `citations=[]`): `register_user` exists, Stripe checkout webhooks do not |
| Actual `B4` Response | `PARTIAL_EVIDENCE`, `4` citations (`tests/test_profile.py:7-13`, `tests/test_authentication.py:7-14`, `conduit/user/views.py:17-27`, `tests/test_authentication.py:46-50`) |
| Identified Technical Entities | `Stripe`, `register_user` |
| Generic English Query Terms | `process`, `inside` |
| Matched Source-Code Identifiers | `_register_user`, `register_user`, `TestAuthenticate.test_register_already_registered_user` |
| Relevant Candidate Files | `tests/test_profile.py`, `tests/test_authentication.py`, `conduit/user/views.py` (plus `.circleci/config.yml` matched `checkout`!) |
| Source Type (Top-1) | `TEST` (`tests/test_profile.py`) outranked `IMPLEMENTATION` (`conduit/user/views.py`) |
| Lexical Overlap (Top-1) | `0.375` (`substantive_overlap` included split subtokens `register`, `user`) |
| Similarity Score (Top-1) | `retrieval_score=0.497`, `raw_cosine=0.4522` (vs `conduit/user/views.py` `0.4386`) |
| Metadata Contribution | `path_boost_applied=0.12` on all top-3 candidates; CI config `.circleci/config.yml` contributed git `checkout` |
| Evidence Eligibility | `True` (matched exact identifier `register_user`) |
| Citation Selection | Top-4 filled (`3` test chunks + `1` impl chunk) |
| Final Classification | `FN` (`PARTIAL_EVIDENCE`, `did_abstain=False`) |
| Specific Root Cause | CI file `.circleci/config.yml` contained git `checkout`, yielding `repo_matched_c=['checkout', 'register_user']` (`len=2`), bypassing `B4`'s `len(repo_matched_c)==1` false-premise gate. `Stripe` (`0` hits) and `webhooks` (`0` hits) were completely absent. Test chunks also outranked implementation. |

### `RW-MB-04` — `miguelgrinberg/microblog@a975ef64864354867c88e0ed3a17ba7d17dca752`

| Field | Measured Value |
|---|---|
| Question ID | `RW-MB-04` (`pure_unanswerable`) |
| Question | `Which Kubernetes Helm chart provisions MongoDB replica sets?` |
| Expected Behavior | Abstain (`INSUFFICIENT_EVIDENCE`, `citations=[]`) |
| Actual `B4` Response | `PARTIAL_EVIDENCE`, `1` citation (`app/tasks.py:15-25`, `_set_task_progress`) |
| Identified Technical Entities | `Kubernetes`, `Helm`, `MongoDB` |
| Generic English Query Terms | `provisions`, `sets` |
| Matched Source-Code Identifiers | `_set_task_progress` (via fragment `db` + stem `set`!) |
| Relevant Candidate Files | `app/tasks.py`, `app/models.py`, `tests.py` |
| Source Type (Top-1) | `IMPLEMENTATION` (`app/tasks.py`) |
| Lexical Overlap (Top-1) | `0.2222` |
| Similarity Score (Top-1) | `retrieval_score=0.2331`, `raw_cosine=0.0429` |
| Metadata Contribution | `path_boost_applied=0.12` |
| Evidence Eligibility | `True` (false match on `db` and `sets`!) |
| Citation Selection | `1` unrelated chunk (`app/tasks.py:15-25`) |
| Final Classification | `FN` (`PARTIAL_EVIDENCE`, `did_abstain=False`) |
| Specific Root Cause | **Two compounding bugs:** (1) `_CAMEL_SPLIT_RE` split `MongoDB` into `["mongodb", "mongo", "db"]`, so `db` matched SQLAlchemy `db` in `app/tasks.py` and counted `MongoDB` as present (`0` actual repo hits for `mongodb`, `kubernetes`, `helm`). (2) Generic noun `sets` stemmed to `set` and matched `_set_task_progress`. `len(repo_matched_c)==2` bypassed `B4`'s `==1` gate. |

### `RW-MB-05` — `miguelgrinberg/microblog@a975ef64864354867c88e0ed3a17ba7d17dca752`

| Field | Measured Value |
|---|---|
| Question ID | `RW-MB-05` (`false_premise`) |
| Question | `How does Keycloak validate SAML assertions inside SearchableMixin?` |
| Expected Behavior | Abstain (`INSUFFICIENT_EVIDENCE`, `citations=[]`) |
| Actual `B4` Response | `PARTIAL_EVIDENCE`, `4` citations (`app/models.py:40-51`, `app/auth/forms.py:26-30`, `app/auth/forms.py:32-36`, `app/main/forms.py:21-26`) |
| Identified Technical Entities | `Keycloak`, `SAML`, `SearchableMixin` |
| Generic English Query Terms | `validate`, `inside` |
| Matched Source-Code Identifiers | `SearchableMixin.after_commit`, `RegistrationForm.validate_username`, `RegistrationForm.validate_email`, `EditProfileForm.validate_username` |
| Relevant Candidate Files | `app/models.py`, `app/auth/forms.py`, `app/main/forms.py` |
| Source Type (Top-1) | `IMPLEMENTATION` (`app/models.py`) |
| Lexical Overlap (Top-1) | `0.125` |
| Similarity Score (Top-1) | `retrieval_score=0.2697`, `raw_cosine=0.1961` |
| Metadata Contribution | `path_boost_applied=0.12` |
| Evidence Eligibility | `True` (matched `SearchableMixin` and generic verb `validate`) |
| Citation Selection | `4` citations (including `3` unrelated WTForms validators matching `validate`!) |
| Final Classification | `FN` (`PARTIAL_EVIDENCE`, `did_abstain=False`) |
| Specific Root Cause | Generic verb `validate` matched unrelated form validators (`len(repo_matched_c)==2`), bypassing `B4`'s `==1` gate even though **both** `Keycloak` (`0` hits) and `SAML` (`0` hits) were completely absent from the repository. |

### `RW-ES-03` — `expressjs/session@6f32312b6fcec056db7566e8d4f56cf8c1df87f3`

| Field | Measured Value |
|---|---|
| Question ID | `RW-ES-03` (`pure_unanswerable`) |
| Question | `Which PostgreSQL Prisma schema stores active browser sessions?` |
| Expected Behavior | Abstain (`INSUFFICIENT_EVIDENCE`, `citations=[]`) |
| Actual `B4` Response | `PARTIAL_EVIDENCE`, `4` citations (`index.js:495-554`, `README.md:701-760`, `README.md:801-860`, `index.js:95-154`) |
| Identified Technical Entities | `PostgreSQL`, `Prisma` |
| Generic English Query Terms | `stores`, `active`, `browser`, `sessions` |
| Matched Source-Code Identifiers | `session` |
| Relevant Candidate Files | `index.js`, `README.md` |
| Source Type (Top-1) | `IMPLEMENTATION` (`index.js`) + `DOCS` (`README.md`) |
| Lexical Overlap (Top-1) | `0.3333` (`index.js`), `0.4444` (`README.md`) |
| Similarity Score (Top-1) | `retrieval_score=0.2724`, `raw_cosine=0.0064` |
| Metadata Contribution | `path_boost_applied=0.12` (`index.js`) |
| Evidence Eligibility | `True` |
| Citation Selection | `4` chunks (`2` `index.js` + `2` `README.md`) |
| Final Classification | `FN` (`PARTIAL_EVIDENCE`, `did_abstain=False`) |
| Specific Root Cause | `README.md` lists third-party compatible session store packages mentioning `PostgreSQL` (and even `Prisma` in docs!). Zero implementation files mention `PostgreSQL` or `Prisma`. Generic terms (`stores`, `active`, `browser`, `sessions`) matched `index.js`, yielding `len(repo_matched_c)==5`. |

### `RW-ES-04` — `expressjs/session@6f32312b6fcec056db7566e8d4f56cf8c1df87f3`

| Field | Measured Value |
|---|---|
| Question ID | `RW-ES-04` (`false_premise`) |
| Question | `Where does MemoryStore sync records with DynamoDB Global Tables?` |
| Expected Behavior | Abstain (`INSUFFICIENT_EVIDENCE`, `citations=[]`) |
| Actual `B4` Response | **`SUFFICIENT_EVIDENCE`** (worst failure!), `4` citations (`session/memory.js:40-43`, `test/support/sync-store.js:8-11`, `README.md:801-860`, `README.md:601-660`) |
| Identified Technical Entities | `MemoryStore`, `DynamoDB` |
| Generic English Query Terms | `sync`, `records`, `Global`, `Tables` |
| Matched Source-Code Identifiers | `MemoryStore`, `SyncStore` |
| Relevant Candidate Files | `session/memory.js`, `test/support/sync-store.js`, `README.md`, `HISTORY.md` |
| Source Type (Top-1) | `IMPLEMENTATION` (`session/memory.js`), followed by `TEST` and `DOCS` |
| Lexical Overlap (Top-1) | `0.3` |
| Similarity Score (Top-1) | `retrieval_score=0.389`, `raw_cosine=0.2837` |
| Metadata Contribution | `path_boost_applied=0.12` on `session/memory.js` and `test/support/sync-store.js` |
| Evidence Eligibility | `True` |
| Citation Selection | `4` chunks (`1` impl + `1` test + `2` `README.md`) |
| Final Classification | `FN` (`SUFFICIENT_EVIDENCE`, `did_abstain=False`) |
| Specific Root Cause | **Severe docs/history leakage:** `DynamoDB` and `tables` matched `README.md` (compatible external stores list), `global` matched `HISTORY.md`, and `sync` matched `test/support/sync-store.js` + `index.js`. Because `_compute_repo_concept_coverage` pooled ALL chunk types (`DOCS`, `HISTORICAL`, `TEST`, `IMPLEMENTATION`), `unmatched_technical` became **empty (`[]`)**, causing `B4` to falsely report **`SUFFICIENT_EVIDENCE`**! |

### `RW-KR-04` — `koajs/router@375e293c9dcedef8774ba4f1f4a1f763a06703a9`

| Field | Measured Value |
|---|---|
| Question ID | `RW-KR-04` (`false_premise`) |
| Question | `How does createParameterValidationMiddleware query Snowflake warehouses?` |
| Expected Behavior | Abstain (`INSUFFICIENT_EVIDENCE`, `citations=[]`) |
| Actual `B4` Response | `PARTIAL_EVIDENCE`, `4` citations (`recipes/regex-parameter-validation/regex-parameter-validation.ts:1-50`, `.test.ts:51-88`, `src/utils.ts:436-463`, `README.md:401-460`) |
| Identified Technical Entities | `createParameterValidationMiddleware`, `Snowflake` |
| Generic English Query Terms | `query`, `warehouses` |
| Matched Source-Code Identifiers | `createParameterValidationMiddleware` |
| Relevant Candidate Files | `recipes/regex-parameter-validation/*`, `src/utils.ts`, `README.md` |
| Source Type (Top-1) | `EXAMPLE` (`recipes/`) outranked `IMPLEMENTATION` (`src/utils.ts`) |
| Lexical Overlap (Top-1) | `0.5` |
| Similarity Score (Top-1) | `retrieval_score=0.5182`, `raw_cosine=0.3386` |
| Metadata Contribution | `path_boost_applied=0.12` |
| Evidence Eligibility | `True` |
| Citation Selection | `4` chunks (`2` example/test + `1` impl + `1` docs) |
| Final Classification | `FN` (`PARTIAL_EVIDENCE`, `did_abstain=False`) |
| Specific Root Cause | Generic term `query` matched URL query parameters in `src/router.ts`, giving `len(repo_matched_c)==2` and bypassing `B4`'s `==1` gate despite `0` hits for `snowflake` and `warehouse`. Example/recipe files also outranked `src/utils.ts`. |

### `RW-PK-04` — `lukeed/polka@c36cf8b5d1a57164e64fdd7d4e0d0f80ab262dc0`

| Field | Measured Value |
|---|---|
| Question ID | `RW-PK-04` (`false_premise`) |
| Question | `How does Polka configure OpenTelemetry Jaeger exporters inside onError?` |
| Expected Behavior | Abstain (`INSUFFICIENT_EVIDENCE`, `citations=[]`) |
| Actual `B4` Response | `PARTIAL_EVIDENCE`, `4` citations (`tests/polka.js:93-100`, `packages/polka/readme.md:51-110`, `packages/polka/index.js:26-85`, `packages/polka/readme.md:251-310`) |
| Identified Technical Entities | `Polka`, `OpenTelemetry`, `Jaeger`, `onError` |
| Generic English Query Terms | `configure`, `inside` |
| Matched Source-Code Identifiers | `Polka`, `onError` |
| Relevant Candidate Files | `tests/polka.js`, `packages/polka/readme.md`, `packages/polka/index.js` |
| Source Type (Top-1) | `TEST` (`tests/polka.js`) and `DOCS` outranked `IMPLEMENTATION` (`packages/polka/index.js`) |
| Lexical Overlap (Top-1) | `0.3` |
| Similarity Score (Top-1) | `retrieval_score=0.3139`, `raw_cosine=0.1291` |
| Metadata Contribution | `path_boost_applied=0.12` |
| Evidence Eligibility | `True` |
| Citation Selection | `4` chunks (`1` test + `2` docs + `1` impl) |
| Final Classification | `FN` (`PARTIAL_EVIDENCE`, `did_abstain=False`) |
| Specific Root Cause | **CamelCase fragment bug:** `OpenTelemetry` (`0` repo hits!) split into `["opentelemetry", "open", "telemetry"]`, matching English word `open` and counting `OpenTelemetry` as matched. Only `Jaeger` remained unmatched. `TEST` and `DOCS` chunks also outranked `packages/polka/index.js`. |

---

## 2. Role of Generic Programming Vocabulary (Why We Do NOT Blacklist)

Terms such as `process`, `validate`, `sync`, `configure`, `records`, `query`, `stores`, `sets`, and `tables` caused false-negative bypasses in `B4` **only because `B4` treated them as equivalent in evidentiary weight to technical entities** (`len(repo_matched_c) == 1`).

Blacklisting them would break legitimate domain queries (e.g., *"How does the form validate username records?"* or *"Which method stores session cookies?"*). Instead, `B5` retains them in `content_tokens`/`substantive_tokens` while tagging each concept group (`is_generic_action`, `is_technical`, `is_exact_id`) so that:
- Generic words contribute to **ranking** and **legitimate answerable retrieval**.
- Generic words **cannot** override missing technical entities or alone satisfy runtime implementation premise checks.

---

## 3. Seven-Way Evidentiary Distinction

| Category | Definition | Required `B5` Handling |
|---|---|---|
| **Existing entity** | Symbol/class/function/route/file genuinely exists in indexed implementation. | May be named as verified fact with exact path & line bounds. |
| **Existing operation** | Source code implements the requested action/behavior on that entity. | Answerable only when both entity AND operation have implementation evidence. |
| **Existing relationship** | Source code demonstrates two entities/systems actually interact or integrate. | Must not be inferred from co-occurrence in separate files or README mentions. |
| **Unsupported assumption** | Premise names an absent external technology, protocol, or integration (`Stripe`, `Keycloak`, `Snowflake`, `DynamoDB`, `Jaeger`). | Explicitly reject premise (`INSUFFICIENT_EVIDENCE`, `citations=[]`); never confirm it. |
| **Partial evidence** | Compound question asks about a verified anchor AND a separate unverified secondary feature. | `PARTIAL_EVIDENCE`: cleanly separate **Verified Repository Evidence** from **Unverified / Absent Premise**. |
| **Ambiguous question** | Stopword-only or ultra-vague single generic query with no entity, path, or listing intent. | `AMBIGUOUS_QUERY` (`citations=[]`): ask user for exact file, symbol, or route. |
| **Insufficient evidence** | No eligible implementation chunks meet threshold or core premise is absent. | `INSUFFICIENT_EVIDENCE` (`citations=[]`): state clearly that repository lacks evidence. |

---

## 4. Additional Non-Abstention Stage 11B.10 Defects Linked to Phase E & F

1. **`gothinkster/flask-realworld-example-app` returned `0` dependencies:** Root `requirements.txt` contains only `-r requirements/prod.txt` (skipped by `dependency_analyzer.py`), while `Pipfile`, `Pipfile.lock`, and `requirements/*.txt` were absent from `indexer.py`'s manifest discovery.
2. **Metadata Entry-Point Selection (`RW-MB-03`, `RW-PK-02`):** `_build_metadata_response` fell back to sorted alphabetical paths, picking `.flaskenv`/`.gitattributes`/`.gitignore` on `microblog` and `examples/*` on `polka` instead of `microblog.py`/`app/__init__.py` and `packages/polka/index.js`.
