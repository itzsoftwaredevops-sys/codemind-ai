# Stage 11B.8 — Threats to Validity & Non-Overclaiming Statement

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b8-evidence-grounding`
- **Scope:** `UNTOUCHED_HELD_OUT_S8` (`6` repositories, `60` prompts, `LOCAL_EXTRACTIVE` only)

---

## 1. Construct Validity

- **Structural vs Semantic Validity:** `citation_path_validity = 1.00` and `citation_line_range_validity = 1.00` measure *structural* bounds only; they do not prove semantic entailment. Semantic support is reported separately in `untouched_semantic_review_single_author.json`.
- **Single-Author Semantic Rubric:** `0` independent human raters participated; **`inter_rater_agreement = N/A`**. Strict unsupported+tangential rate (`9/57 = 0.1579`) and false-premise-only rate (`1/57 = 0.0175`) depend on author judgment and should be treated as upper/exploratory estimates until independent adjudication is completed.
- **Unanswerable Query Design:** Most unanswerable prompts (`19/20`) ask about absent external technologies (Kafka, MongoDB, SAML2, Terraform, gRPC, Stripe, etc.). The one entity-anchored false-premise prompt (`S8-EB-08` mentioning real `EventsController` + absent `Keycloak`/`JWT`) **failed to abstain** (`FN=1`), showing that lexical/identifier gating alone does not catch every plausible false premise.

## 2. Internal Validity

- **Code-Freeze Enforcement:** `scripts/evaluate_stage_11b8.py` asserted exact SHA-256 matches for `embeddings.py` and `copilot_agent.py` against `RETRIEVAL_CONFIGURATION_MANIFEST.json` before executing on `S8`. Neither file was modified after results were observed.
- **Boilerplate File SHA-256 Overlap:** `dataset_audit_v4.json` reported `zero_file_sha256_overlap_verified: false` because `s8-py-library-circulation/requirements.txt` (`402dd3b4...`) matches `untouched_ts_py_microgrid/requirements.txt` (`'fastapi>=0.115.0\nsqlalchemy>=2.0.30\n'`). Zero source-code files (`0/24` other files) and zero prompt texts (`0/60`) overlap.
- **Chunker Boundary Artifact (`S8-SP-05`):** Python AST symbol chunking dropped module-level `sensor_bp = Blueprint(...)` and `@sensor_bp.*` decorators sitting outside `def` bodies in `web.py`, causing `B2` to falsely abstain on an answerable Flask route question.

## 3. External Validity

- **All `6/6` `UNTOUCHED_HELD_OUT_S8` Repos Are First-Party Fixtures:** Because `pillarjs/escape-html` returned HTTP `404` and `lukeed/mri` (MIT @ `62b9ce4f`) timed out downloading `src/index.js` on the workstation network, `s8_js_text_sanitize` was authored locally as a clean fallback. Small (`3`–`5` file) fixtures cannot represent large multi-hundred-file production monorepos, legacy dialects, or deep call graphs.
- **Language & Framework Coverage:** Only Python, TypeScript, JavaScript, and SQL DDL were evaluated. No claims are made for Java, Go, Rust, C#, or PHP.
- **External Generative LLMs Excluded:** Zero calls were made to Gemini, Claude, or OpenAI (`EXT-4` remains external/blocked under `₦0` budget). Findings apply strictly to the deterministic `LOCAL_EXTRACTIVE` pipeline.
- **Windows Security Scanner Gap:** `Semgrep` and `OSV-Scanner` remain `TOOL_UNAVAILABLE` locally on Windows (`KI-005`); Linux container verification belongs to hosted GitHub Actions CI.

## 4. Conclusion Validity

- **Small Cluster Count (`n = 6` Repos, `60` Prompts):** Prompts within the same repository are clustered, so Wilson CIs assuming independent Bernoulli trials (`0.835`–`0.9862` for `B2` `Recall@1` hit rate) likely **underestimate uncertainty**. Cluster-aware per-repo min–max / IQR spreads are reported alongside pooled metrics to avoid overstated precision.
- **Usability & Human Usefulness:** The planned human usability study remains **`PREPARED, NOT CONDUCTED`**. No human usefulness or developer-productivity claims are made.
