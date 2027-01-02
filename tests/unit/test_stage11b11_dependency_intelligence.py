"""Stage 11B.11 unit tests for expanded Python dependency manifest & lockfile intelligence."""

from __future__ import annotations

import json
from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.static_analysis.dependency_analyzer import analyze_dependencies


def test_pipfile_and_pipfile_lock_dedup_runtime_dev_and_transitive(tmp_path: Path) -> None:
    (tmp_path / "Pipfile").write_text(
        '[packages]\nFlask = "*"\n"PyJWT" = ">=2.0"\n\n[dev-packages]\npytest = "*"\n',
        encoding="utf-8",
    )
    lock_data = {
        "default": {
            "flask": {"version": "==3.0.3"},
            "pyjwt": {"version": "==2.9.0"},
            "werkzeug": {"version": "==3.0.4"},
        },
        "develop": {
            "pytest": {"version": "==8.3.2"},
            "pluggy": {"version": "==1.5.0"},
        },
    }
    (tmp_path / "Pipfile.lock").write_text(json.dumps(lock_data), encoding="utf-8")

    idx = index_repository(tmp_path)
    res = analyze_dependencies(repo_root=tmp_path, indexed_files=idx.files, parse_results=[])
    by_canon = {d.canonical_name: d for d in res.declared_dependencies}

    # Zero double-counting across Pipfile and Pipfile.lock
    assert len(res.declared_dependencies) == 5
    assert by_canon["flask"].dependency_type == "DIRECT"
    assert by_canon["flask"].category == "RUNTIME"
    assert by_canon["flask"].resolved_version == "3.0.3"
    assert by_canon["flask"].is_direct is True
    assert set(by_canon["flask"].source_manifests) == {"Pipfile", "Pipfile.lock"}

    # Range spec never falsely inferred without lockfile, lockfile fills resolved_version
    assert by_canon["pyjwt"].version_spec == ">=2.0"
    assert by_canon["pyjwt"].resolved_version == "2.9.0"

    assert by_canon["pytest"].dependency_type == "DEV"
    assert by_canon["pytest"].resolved_version == "8.3.2"

    # Lockfile-only packages are strictly TRANSITIVE, never DIRECT
    assert by_canon["werkzeug"].dependency_type == "TRANSITIVE"
    assert by_canon["werkzeug"].is_direct is False
    assert by_canon["pluggy"].dependency_type == "TRANSITIVE"
    assert by_canon["pluggy"].is_direct is False


def test_poetry_pyproject_and_poetry_lock_groups_and_optional(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """
[tool.poetry.dependencies]
python = "^3.12"
fastapi = "^0.115.0"
uvicorn = {version = ">=0.30", optional = true}

[tool.poetry.group.dev.dependencies]
ruff = "^0.9.0"
""",
        encoding="utf-8",
    )
    (tmp_path / "poetry.lock").write_text(
        """
[[package]]
name = "fastapi"
version = "0.115.6"

[[package]]
name = "starlette"
version = "0.41.3"
""",
        encoding="utf-8",
    )

    idx = index_repository(tmp_path)
    res = analyze_dependencies(repo_root=tmp_path, indexed_files=idx.files, parse_results=[])
    by_canon = {d.canonical_name: d for d in res.declared_dependencies}

    assert "python" not in by_canon
    assert by_canon["fastapi"].dependency_type == "DIRECT"
    assert by_canon["fastapi"].resolved_version == "0.115.6"
    assert by_canon["uvicorn"].dependency_type == "OPTIONAL"
    # Never infer resolved version from range spec >=0.30
    assert by_canon["uvicorn"].resolved_version is None
    assert by_canon["ruff"].dependency_type == "DEV"
    assert by_canon["ruff"].resolved_version is None
    assert by_canon["starlette"].dependency_type == "TRANSITIVE"
    assert by_canon["starlette"].is_direct is False


def test_pep621_requirements_variants_uv_lock_and_malformed_files(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """
[project]
name = "demo"
dependencies = ["httpx>=0.27", "pydantic==2.9.2"]

[project.optional-dependencies]
docs = ["mkdocs>=1.6"]
s3 = ["boto3>=1.34"]
""",
        encoding="utf-8",
    )
    (tmp_path / "requirements.txt").write_text("-r requirements/prod.txt\n", encoding="utf-8")
    req_dir = tmp_path / "requirements"
    req_dir.mkdir()
    (req_dir / "prod.txt").write_text(
        "gunicorn>=22.0\ngit+https://example.com/foo.git\n", encoding="utf-8"
    )
    (req_dir / "dev.txt").write_text("pytest==8.3.1\n", encoding="utf-8")
    (tmp_path / "uv.lock").write_text(
        '[[package]]\nname = "anyio"\nversion = "4.6.2"\n\n'
        '[[package]]\nname = "demo"\nversion = "0.1.0"\nsource = { editable = "." }\n',
        encoding="utf-8",
    )
    # Malformed manifest must NOT crash analyzer
    (tmp_path / "Pipfile.lock").write_text("{invalid json", encoding="utf-8")

    idx = index_repository(tmp_path)
    res = analyze_dependencies(repo_root=tmp_path, indexed_files=idx.files, parse_results=[])
    by_canon = {d.canonical_name: d for d in res.declared_dependencies}

    assert by_canon["httpx"].resolved_version is None
    assert by_canon["pydantic"].resolved_version == "2.9.2"
    assert by_canon["mkdocs"].dependency_type == "DEV"
    assert by_canon["boto3"].category == "EXTRAS"
    assert by_canon["gunicorn"].dependency_type == "DIRECT"
    assert by_canon["pytest"].dependency_type == "DEV"
    assert by_canon["anyio"].dependency_type == "TRANSITIVE"
    assert "demo" not in by_canon
    assert any("include/constraint directive" in m for m in res.parsing_limitations)
    assert any("uv.lock parsed statically" in m for m in res.parsing_limitations)
    assert any("Pipfile.lock" in m for m in res.parsing_limitations)


def test_multiple_manifests_and_npm_taxonomy_preserved(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps(
            {"dependencies": {"express": "^4.19.2"}, "devDependencies": {"vitest": "^2.0.0"}}
        ),
        encoding="utf-8",
    )
    sub = tmp_path / "packages" / "cli"
    sub.mkdir(parents=True)
    (sub / "package.json").write_text(
        json.dumps({"dependencies": {"commander": "^12.1.0"}}),
        encoding="utf-8",
    )
    idx = index_repository(tmp_path)
    res = analyze_dependencies(repo_root=tmp_path, indexed_files=idx.files, parse_results=[])
    by_key = {(d.manifest_path, d.name): d for d in res.declared_dependencies}
    assert by_key[("package.json", "express")].ecosystem == "npm"
    assert by_key[("package.json", "express")].dependency_type == "DIRECT"
    assert by_key[("package.json", "express")].resolved_version is None
    assert by_key[("package.json", "vitest")].dependency_type == "DEV"
    assert by_key[("packages/cli/package.json", "commander")].ecosystem == "npm"
