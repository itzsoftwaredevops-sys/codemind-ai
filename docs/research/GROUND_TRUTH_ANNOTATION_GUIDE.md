# Ground-Truth Annotation Guide — CODEMIND AI

**Status:** Protocol Ready for Stage 11B.6 · **Principle:** Ground truth must remain strictly independent of CODEMIND AI analyzer outputs.

## 1. Anti-Leakage & Independence Rules

1. **Never copy analyzer predictions** (`architecture_edges`, `api_endpoints`, `security_findings`, or Copilot text) into a ground-truth manifest.
2. Annotate directly from raw source files at a **pinned Git commit SHA** (or fixed generator seed).
3. Maintain strict separation between splits in [`DATASET_REGISTRY.json`](./DATASET_REGISTRY.json):
   - `DEVELOPMENT`: Debugging and unit checks.
   - `VALIDATION`: Prompt/rule tuning.
   - `HELD_OUT`: Final unbiased evaluation (do not tune heuristics on this split).
   - `REAL_WORLD_PUBLIC`: Unseen permissive-licensed public repositories.

## 2. Construct Coverage Requirements

Each annotated evaluation suite should include:
- **Positive cases:** Valid internal imports, declared FastAPI/Express/Next.js routes, declared SQL/Prisma/SQLAlchemy foreign keys, real seeded security defects.
- **Negative controls:** Safe `subprocess.run(..., shell=False)`, parameterized SQL, unrelated non-importing modules, clean repos with zero routes/DB tables.
- **Ambiguous constructs:** Heuristic inferred DB column relationships (`is_declared=false`), dynamic Express middleware mounts, inline arrow handlers (`"<inline>"`).
- **Unsupported cases:** Languages without AST adapters (e.g., COBOL, Rust, Go) and questions asking about code absent from the repository (tests honest abstention).

## 3. Reproducibility Protocol

- Record the generator `random_seed` (`20261231` default) for every synthetic fixture.
- Store SHA-256 of every ground-truth manifest alongside the Git commit SHA under test.
- Keep fixtures lightweight (<2 MB per repo) for reproducibility on constrained developer workstations.
