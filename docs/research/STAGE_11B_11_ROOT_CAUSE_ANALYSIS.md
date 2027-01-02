# Stage 11B.11 — Root-Cause Analysis Summary

- **Date:** `2027-01-02`
- **Detailed Companion Report:** [`docs/research/KI_015_REAL_WORLD_ROOT_CAUSE_ANALYSIS.md`](./KI_015_REAL_WORLD_ROOT_CAUSE_ANALYSIS.md)
- **Consumed Diagnostic Corpus:** 5 Stage 11B.10 verified-MIT public repos (`22` prompts, `B4` frozen @ `28a4fbb7`)

## Summary of Systemic Root Causes Identified

1. **CamelCase Splitting of External Technical Proper Nouns (`RW-MB-04`, `RW-PK-04`):** `_CAMEL_SPLIT_RE` broke `MongoDB` into `db`, `DynamoDB` into `db`, and `OpenTelemetry` into `open`, allowing unrelated SQL/English words to satisfy concept coverage for completely absent technologies.
2. **Unseparated Documentation, History, CI & Test Evidence (`RW-FR-05`, `RW-ES-03`, `RW-ES-04`, `RW-PK-04`):** `_compute_repo_concept_coverage` pooled `README.md`, `HISTORY.md`, `.circleci/config.yml`, and `tests/*` with runtime application code, letting README store lists (`PostgreSQL`, `Prisma`, `DynamoDB`) and git `checkout` fabricate implementation support.
3. **Generic Vocabulary Equal-Weighting Bypass (`RW-FR-05`, `RW-MB-04`, `RW-MB-05`, `RW-KR-04`):** Generic programming words (`validate`, `query`, `sets`, `stores`, `sync`, `process`, `records`) satisfied `B4`'s `len(repo_matched_c) == 1` guard alongside a real entity, letting absent external technologies bypass abstention.
4. **Source-Type Blindness in Retrieval Ranking (`RW-FR-05`, `RW-KR-04`, `RW-PK-04`):** `tests/`, `recipes/`, and `readme.md` routinely outranked primary runtime implementation files (`conduit/user/views.py`, `src/utils.ts`, `packages/polka/index.js`).
5. **Missing Python Lockfile/Variant Manifest Support (`flask-realworld`):** `Pipfile`, `Pipfile.lock`, `poetry.lock`, `uv.lock`, and `requirements/*.txt` + `-r` includes were not parsed.
6. **Alphabetical Metadata Fallback (`RW-MB-03`, `RW-PK-02`):** Dotfiles and `examples/*` beat confirmed application/library entry points during metadata queries.

## Targeted Stage 11B.11 Fixes (`B5` Design Blueprint)

- Exact-identifier concept coverage for technical proper nouns/acronyms (never split `MongoDB` -> `db` or `OpenTelemetry` -> `open`).
- Source-type classification (`IMPLEMENTATION`, `TEST`, `DOCS`, `CONFIG`, `CI_CONFIG`, `EXAMPLE`, `GENERATED`, `MANIFEST`, `HISTORICAL`) with aspect-aware weights and implementation-scoped premise validation.
- Non-destructive generic vocabulary tagging (retain for recall, gate premise validation).
- Smoothed BM25-style lexical scoring + repo-specific IDF + adaptive eligibility.
- Generalized compound-partial vs false-premise validation plus explicit `AMBIGUOUS_QUERY` / `UNSUPPORTED_CAPABILITY` handling.
- Expanded Python dependency analyzer (Phase E) and repository entry-point analyzer (Phase F).
