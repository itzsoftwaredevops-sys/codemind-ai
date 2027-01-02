# Stage 11B.10 — Real-World Legacy Repository Evaluation (Frozen `B4`)

- **Date:** `2027-01-02` · **Frozen System:** `B4` (`main` @ `28a4fbb73c57deec3553fb0d751d58ea400a51ff`, **zero tuning**)
- **Raw Evidence:** [`evidence/stage-11b10-2027-01-01/real_world_evaluation_results.json`](./evidence/stage-11b10-2027-01-01/real_world_evaluation_results.json)
- **Independent Ground Truth (authored before running CODEMIND):** [`evidence/stage-11b10-2027-01-01/real_world_ground_truth.json`](./evidence/stage-11b10-2027-01-01/real_world_ground_truth.json)
- **Safety Boundaries:** Zero imported code executed, zero dependencies installed, zero offensive security scans, zero third-party vulnerability claims, zero external LLM calls (**₦0**). Disposable download dir removed (`TMP_CLEANED = True`).

---

## 1. Selected Verified-MIT Legacy Repositories (5-Indicator Rubric)

All `5` repositories satisfied `L1` (`>= 5 yr` maintenance span), `L2` (older framework conventions), `L3` (multi-layer architecture), `L4` (modernization relevance), and `L5` (verified `MIT` `LICENSE` file in root):

| Repo | Owner / Commit SHA | Span | License Evidence | Files / Lines | Languages | Runtime (`ms`) |
| :--- | :--- | :---: | :--- | :---: | :--- | :---: |
| `gothinkster/flask-realworld-example-app` | `4b95fb2227` | `5.3 yr` | `LICENSE` (`MIT`) | `45 / 2,458` | Python, YAML | `495.51` |
| `miguelgrinberg/microblog` | `a975ef6486` | `12.3 yr` | `LICENSE` (`MIT`) | `73 / 2,983` | Python, HTML, Docker, MD, Shell | `2,064.54` |
| `expressjs/session` | `6f32312b6f` | `12.8 yr` | `LICENSE` (`MIT`) | `28 / 7,123` | JavaScript, YAML, MD, JSON | `1,943.54` |
| `koajs/router` | `375e293c9d` | `7.5 yr` | `LICENSE` (`MIT`) | `61 / 24,551` | TypeScript, JSON, MD, Shell, YAML | `6,115.03` |
| `lukeed/polka` | `c36cf8b5d1` | `7.3 yr` | `license` (`MIT`) | `152 / 6,166` | JS, JSON, MD, HTML, CSS, YAML | `5,065.50` |

## 2. Static Extraction, Recommendations & Report Generation

| Repo | Nodes | Edges | Deps | Cycles | API Eps (Sample Hits) | DB Entities (Sample) | Chunks | Refac. Grounded | Test Gaps | MD Report |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `flask-realworld` | `30` | `43` | **`0`** *(Pipfile)* | `2` | `19` (`3/3`) | `5` (`2/2`) | `220` | `12/12` | `17` | `5,273 B` |
| `microblog` | `34` | `42` | `54` | `0` | `35` (`2/2`) | `5` (`0/0`) | `242` | `8/8` | `38` | `5,327 B` |
| `express-session` | `14` | `12` | `16` | `0` | `0` (`0/0`) | `0` (`0/0`) | `139` | `21/21` | `4` | `4,829 B` |
| `koa-router` | `44` | `75` | `27` | `9` | `0` (`0/0`) | `0` (`0/0`) | `358` | `25/25` | `29` | `4,899 B` |
| `polka` | `62` | `35` | `82` | `0` | `0` (`0/0`) | `0` (`0/0`) | `241` | `8/8` | `6` | `4,976 B` |

- **Key Static Gap Identified:** `gothinkster/flask-realworld-example-app` uses `Pipfile`/`Pipfile.lock`, which `dependency_analyzer.py` does not yet parse (`0` declared deps extracted).
- **Strengths:** `100%` of sampled real-world Flask endpoints (`5/5`) and SQLAlchemy tables (`2/2`), `74/74` grounded refactoring paths, `5/5` assessment Markdown reports generated cleanly, `73/73` (`1.0000`) structurally valid citations.

## 3. Frozen `B4` Copilot Generalization (Critical Honest Finding!)

- **Overall (`22` Prompts: `12` non-abstaining, `10` unanswerable/false-premise):**
  - **Answerable/Metadata Coverage:** **`12/12 = 1.0000`** (`FP = 0`).
  - **Non-metadata Answerable Target Citation Hit Rate:** **`7/7 = 1.0000`** (`RW-FR-01/02`, `RW-MB-01/02`, `RW-ES-01`, `RW-KR-01`, `RW-PK-01`).
  - **Abstention (`should_abstain=True` positive class):** **`TP=3, FP=0, FN=7, TN=12` -> `Precision = 1.0000`, `Recall = 0.3000`, `F1 = 0.4615`**.
  - *Compare honestly against synthetic `S9`:* `S9` achieved `F1 = 0.8889` (`R = 0.9032`); real-world multi-file repos (`139`–`358` chunks) exposed a **major generalization gap** in abstention recall (`-0.6032`).

### Exact Failure Analysis (Unconcealed, No Post-Hoc `B4` Edits)

| Failure ID | Slice | Observed `evidence_state` | Root Cause |
| :--- | :--- | :---: | :--- |
| `RW-FR-05` | `false_premise` | `PARTIAL_EVIDENCE` | Generic words (`process`, `checkout`, `inside`) matched tests/views alongside real `register_user` -> `repo_matched_c > 1` bypassed `B4`'s `== 1` rule. |
| `RW-MB-04` | `pure_unanswerable` | `PARTIAL_EVIDENCE` | Generic token (`sets`, `chart`) matched `app/tasks.py` across `242` chunks. |
| `RW-MB-05` | `false_premise` | `PARTIAL_EVIDENCE` | Generic word (`validate`) matched `forms.py` alongside `SearchableMixin`. |
| `RW-ES-03` | `pure_unanswerable` | `PARTIAL_EVIDENCE` | Generic tokens (`stores`, `active`, `sessions`) matched `index.js` & `README.md`. |
| `RW-ES-04` | `false_premise` | **`SUFFICIENT_EVIDENCE`** | Worst case: `"sync"`, `"records"`, `"tables"` matched `test/support/sync-store.js` & `README.md` alongside `MemoryStore` (zero DynamoDB present). |
| `RW-KR-04` | `false_premise` | `PARTIAL_EVIDENCE` | `"query"` matched recipes/utils/README alongside `createParameterValidationMiddleware`. |
| `RW-PK-04` | `false_premise` | `PARTIAL_EVIDENCE` | `"configure"` matched `readme.md` / `tests/polka.js` alongside `Polka` / `onError`. |
| `RW-MB-03`, `RW-PK-02` | `metadata` | `SUFFICIENT_EVIDENCE` | Valid metadata answer, but first `4` citations picked dotfiles (`.flaskenv`, `.gitignore`) or `examples/*` alphabetically before `app/__init__.py` / `packages/polka/index.js`. |

## 4. Scientific Takeaway

Synthetic micro-benchmarks (`3`–`5` files) **overestimate** lexical/concept abstention recall on real-world repositories (`139`–`358` chunks) because incidental English words (`process`, `validate`, `sync`, `configure`, `records`, `query`, `stores`) appear naturally in docs, tests, and helper code. However, `6/7` missed abstentions still degraded honestly to **`PARTIAL_EVIDENCE`** rather than confident hallucination, and **100%** of citations stayed structurally valid (`73/73`). Future Stage 11B.11 work should distinguish **unmatched technical proper nouns/acronyms** directly from generic verb matches rather than counting `repo_matched_c == 1`.
