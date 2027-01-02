# Stage 11B.11 — Threats to Validity & Limitations

- **Date:** `2027-01-02`

## 1. Internal Validity
- **No independent human raters yet:** Atomic claim support (`0/166` unsupported on `B5`) and citation relevance (`95/166`) were computed via deterministic automated checks (`AGENT_ASSISTED_DETERMINISTIC_CHECK`, `human_raters=0`, `inter_rater_agreement="N/A"`). Blinded human review remains prepared (`docs/research/human_review/`) but unexecuted.
- **B4 retrieval MRR/Recall logging omission:** `scripts/evaluate_stage_11b11.py` ran `b4_mod.run_copilot_agent(...)` verbatim but did not invoke `b4_mod.rank_chunks_hybrid(...)` separately, so `B4` MRR/Recall@k are recorded as `not logged` rather than reported as `0.0`.
- **Single-author ground truth:** Although authored before running CODEMIND and anchored to verified files/manifests/symbols, questions were drafted by the research pipeline rather than blind external practitioners.

## 2. External Validity
- **Sample size & library skew:** `8` permissive-license public repos (`4` Python libraries, `4` JS middleware/CLI packages) with `17`–`221` files (`45`–`825` chunks). Findings may not generalize identically to large monorepos (`>10,000` files), enterprise private codebases, or non-JS/TS/Python languages.
- **Standardized metadata/dependency templates:** `9` duplicate exact strings exist across the `80` prompts (`7` repeats of `"List the files inside this repository structure."` and `2` JS dependency prompts).
- **Entry-point library bias:** `entrypoint_analyzer.py` achieved `4/4` on JS packages (`package.json` `main`/`exports`) but `0/4` on importable Python libraries lacking `create_app`, `__main__.py`, or `[project.scripts]`.
- **Known-tech dictionary coverage:** `_KNOWN_TECH_TERMS` recognizes common cloud/DB/auth/observability technologies; obscure or newly coined external product names without CamelCase/acronym cues could still slip past the exact-tech false-premise trigger unless caught by the generic/non-generic ratio rules.

## 3. Construct & Operational Validity
- **PEP 735 `[dependency-groups]`:** Three Python repos (`itsdangerous`, `flask-sqlalchemy`, `asyncer`) use PEP 735 `[dependency-groups]` in `pyproject.toml`, which are not yet extracted as direct dev declarations (`uv.lock` still resolves pinned versions).
- **Deterministic extractive mode only:** All evaluation ran in `LOCAL_EXTRACTIVE` mode (**₦0** budget). Live external LLM synthesis (`GEMINI`/`CLAUDE`/`OPENAI`) remains unverified in Stage 11B.11.
- **Latency on constrained host:** Measured sequentially on Windows 11 (~700 MB free RAM); `B5` median `2.96s` / p95 `5.55s` reflects local CPU/Python 3.14 execution without pgvector HNSW pushdown.
- **Usability study unexecuted:** All 18 Federal University Dutse study instruments remain `PREPARED — NOT CONDUCTED`.
