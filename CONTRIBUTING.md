# Contributing to CODEMIND AI

Thank you for contributing to CODEMIND AI. This repository follows disciplined, phased, test-driven engineering practices.

## Workflow Rules

1. **Follow Phased Scope:** Implement only the authorized phase and acceptance criteria. Do not bundle unrelated refactoring or speculative features.
2. **Branch & Commit Hygiene:**
   - Use descriptive branches (`feat/...`, `fix/...`, `docs/...`, `test/...`).
   - Use Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
   - One logical change per commit.
3. **Code Quality Standards:**
   - **Python:** Python 3.12+ compatible, full type annotations, Pydantic validation, Ruff formatting/linting, mypy type checking, pytest tests.
   - **TypeScript:** Strict mode (`strict: true`), Zod schema validation, ESLint, Next.js App Router conventions.
4. **Security & Secrets:**
   - Never commit `.env`, API keys, tokens, or private certificates.
   - Never execute untrusted repository code during static analysis.
   - Never log credentials, tokens, or full sensitive source snippets.
5. **Evidence & Testing:**
   - Every feature requires real unit/integration tests.
   - Never fabricate analysis outputs, benchmarks, or test results.
   - Document any unexecuted checks or environmental limitations honestly in `CODEMIND_TEST_REPORT.md` and `CODEMIND_KNOWN_ISSUES.md`.

## Verification Before Opening a PR

Run the verification script for the active phase:

```powershell
python scripts/verify_env.py
python -m pytest tests/unit
```

Update `CODEMIND_CHANGELOG.md` and `CODEMIND_TEST_REPORT.md` when completing phase milestones.
