"""Phase 0 repository structure, documentation, and security hygiene verification script."""

from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_DIRS = [
    "apps/web",
    "apps/api/src/codemind_api",
    "apps/worker/src/codemind_worker",
    "packages/shared",
    "packages/ui",
    "packages/analysis-core/src/analysis_core",
    "packages/language-adapters/src/language_adapters",
    "packages/ai-core/src/ai_core",
    "infrastructure/docker/postgres",
    "scripts",
    "docs/architecture",
    "docs/research/evidence",
    "docs/api",
    "docs/development",
    "docs/security",
    "tests/unit",
    "tests/fixtures",
    "tests/integration",
    "tests/benchmarks",
    ".github/workflows",
]

REQUIRED_FILES = [
    ".gitignore",
    ".gitattributes",
    ".env.example",
    "docker-compose.yml",
    "package.json",
    "pnpm-workspace.yaml",
    "pyproject.toml",
    "tsconfig.base.json",
    "README.md",
    "CONTRIBUTING.md",
    "LICENSE",
    "AGENTS.md",
    "CODEMIND_ROADMAP.md",
    "CODEMIND_CHANGELOG.md",
    "CODEMIND_ARCHITECTURE.md",
    "CODEMIND_TEST_REPORT.md",
    "CODEMIND_KNOWN_ISSUES.md",
    "CODEMIND_RESEARCH_LOG.md",
    "docs/PRD.md",
    "docs/architecture/SYSTEM_ARCHITECTURE.md",
    "docs/architecture/DATABASE_DESIGN.md",
    "docs/architecture/ADR.md",
    "docs/security/SECURITY_MODEL.md",
    "docs/api/API_SPECIFICATION.md",
    "docs/research/RESEARCH_METHODOLOGY.md",
    "docs/development/TESTING_STRATEGY.md",
    "docs/development/IMPLEMENTATION_ROADMAP.md",
    "docs/development/DEVELOPMENT_GUIDE.md",
    ".github/workflows/ci.yml",
]

REQUIRED_ENV_KEYS = {
    "APP_ENV",
    "JWT_SECRET_KEY",
    "APP_ENCRYPTION_KEY",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "DATABASE_URL",
    "REDIS_URL",
    "CELERY_BROKER_URL",
    "STORAGE_ROOT",
    "MAX_UPLOAD_SIZE_MB",
    "AI_ALLOW_EXTERNAL_EGRESS_DEFAULT",
}


def parse_env_example(path: Path) -> dict[str, str]:
    """Parse KEY=VALUE pairs from .env.example."""
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip()
    return values


def verify_repository() -> list[str]:
    """Return a list of verification errors; empty list means success."""
    errors: list[str] = []

    for rel_dir in REQUIRED_DIRS:
        if not (ROOT / rel_dir).is_dir():
            errors.append(f"Missing directory: {rel_dir}")

    for rel_file in REQUIRED_FILES:
        if not (ROOT / rel_file).is_file():
            errors.append(f"Missing file: {rel_file}")

    if (ROOT / ".env").exists():
        errors.append("Security violation: .env file exists in workspace root.")

    env_example = ROOT / ".env.example"
    if env_example.is_file():
        env_keys = set(parse_env_example(env_example).keys())
        missing_keys = sorted(REQUIRED_ENV_KEYS - env_keys)
        if missing_keys:
            errors.append(f"Missing keys in .env.example: {', '.join(missing_keys)}")

    for json_rel in [
        "package.json",
        "tsconfig.base.json",
        "apps/web/package.json",
        "packages/shared/package.json",
        "packages/ui/package.json",
    ]:
        json_path = ROOT / json_rel
        if json_path.is_file():
            try:
                json.loads(json_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid JSON in {json_rel}: {exc}")

    for toml_rel in [
        "pyproject.toml",
        "apps/api/pyproject.toml",
        "apps/worker/pyproject.toml",
        "packages/analysis-core/pyproject.toml",
        "packages/language-adapters/pyproject.toml",
        "packages/ai-core/pyproject.toml",
    ]:
        toml_path = ROOT / toml_rel
        if toml_path.is_file():
            try:
                tomllib.loads(toml_path.read_text(encoding="utf-8"))
            except tomllib.TOMLDecodeError as exc:
                errors.append(f"Invalid TOML in {toml_rel}: {exc}")

    return errors


def main() -> int:
    errors = verify_repository()
    if errors:
        print("CODEMIND AI Phase 0 verification FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("CODEMIND AI Phase 0 verification PASSED.")
    print(f"Verified {len(REQUIRED_DIRS)} directories and {len(REQUIRED_FILES)} files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
