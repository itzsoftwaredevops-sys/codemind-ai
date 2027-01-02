"""Stage 11B.11 unit tests for repository entry-point discovery and metadata prioritization."""

from __future__ import annotations

from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.static_analysis.entrypoint_analyzer import (
    CLI_ENTRYPOINT,
    CONFIRMED_APP,
    EXAMPLE_ENTRYPOINT,
    LIBRARY_EXPORT,
    PROBABLE_APP,
    TEST_ENTRYPOINT,
    detect_repository_entrypoints,
    select_representative_metadata_files,
)


def test_python_flask_factory_cli_test_and_dotfile_deprioritization(tmp_path: Path) -> None:
    (tmp_path / ".flaskenv").write_text("FLASK_APP=microblog.py\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text("*.pyc\n", encoding="utf-8")
    (tmp_path / "microblog.py").write_text(
        "from app import create_app\napp = create_app()\n", encoding="utf-8"
    )
    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "__init__.py").write_text(
        "from flask import Flask\ndef create_app():\n    return Flask(__name__)\n", encoding="utf-8"
    )
    pkg = tmp_path / "cli_pkg"
    pkg.mkdir()
    (pkg / "__main__.py").write_text("print('run')\n", encoding="utf-8")
    (tmp_path / "tests.py").write_text("def test_ok(): pass\n", encoding="utf-8")

    idx = index_repository(tmp_path)
    eps = detect_repository_entrypoints(repo_root=tmp_path, indexed_files=idx.files)
    by_path = {e.file_path: e for e in eps}

    assert by_path["app/__init__.py"].category == CONFIRMED_APP
    assert by_path["microblog.py"].category == PROBABLE_APP
    assert by_path["cli_pkg/__main__.py"].category == CLI_ENTRYPOINT
    assert by_path["tests.py"].category == TEST_ENTRYPOINT
    assert ".flaskenv" not in by_path

    bounds = {f.path: max(1, f.line_count) for f in idx.files}
    ranked_eps, rep = select_representative_metadata_files(
        file_line_bounds=bounds,
        structural_context={
            "entrypoints": [{"file_path": e.file_path, "category": e.category} for e in eps]
        },
        question="List the files inside this repository structure.",
    )
    assert ranked_eps[0] == "app/__init__.py"
    assert rep[0] == "app/__init__.py"
    assert ".flaskenv" not in rep
    assert ".gitignore" not in rep


def test_monorepo_package_json_exports_bin_and_examples(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text('{"private": true}\n', encoding="utf-8")
    polka_dir = tmp_path / "packages" / "polka"
    polka_dir.mkdir(parents=True)
    (polka_dir / "package.json").write_text(
        '{"name": "polka", "main": "./index.js", "bin": {"polka-cli": "./bin.js"}}\n',
        encoding="utf-8",
    )
    (polka_dir / "index.js").write_text("module.exports = function polka() {};\n", encoding="utf-8")
    (polka_dir / "bin.js").write_text("#!/usr/bin/env node\n", encoding="utf-8")
    ex_dir = tmp_path / "examples" / "demo"
    ex_dir.mkdir(parents=True)
    (ex_dir / "index.js").write_text("console.log('demo');\n", encoding="utf-8")

    idx = index_repository(tmp_path)
    eps = detect_repository_entrypoints(repo_root=tmp_path, indexed_files=idx.files)
    by_path = {e.file_path: e for e in eps}

    assert by_path["packages/polka/index.js"].category == LIBRARY_EXPORT
    assert by_path["packages/polka/index.js"].package_root == "packages/polka"
    assert by_path["packages/polka/bin.js"].category == CLI_ENTRYPOINT
    assert by_path["examples/demo/index.js"].category == EXAMPLE_ENTRYPOINT

    bounds = {f.path: max(1, f.line_count) for f in idx.files}
    _, rep = select_representative_metadata_files(
        file_line_bounds=bounds,
        structural_context={
            "entrypoints": [{"file_path": e.file_path, "category": e.category} for e in eps]
        },
        question="List the files inside this repository structure.",
    )
    assert rep[0] == "packages/polka/index.js"
    assert "examples/demo/index.js" not in rep[:2]

    # Explicit example query still surfaces examples
    _, ex_rep = select_representative_metadata_files(
        file_line_bounds=bounds,
        structural_context={
            "entrypoints": [{"file_path": e.file_path, "category": e.category} for e in eps]
        },
        question="List the example files in this repository.",
    )
    assert ex_rep[0] == "examples/demo/index.js"


def test_pyproject_scripts_detected_as_cli_entrypoint(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "tool"\n\n[project.scripts]\nmytool = "mytool.cli:main"\n',
        encoding="utf-8",
    )
    src = tmp_path / "src" / "mytool"
    src.mkdir(parents=True)
    (src / "cli.py").write_text("def main(): pass\n", encoding="utf-8")

    idx = index_repository(tmp_path)
    eps = detect_repository_entrypoints(repo_root=tmp_path, indexed_files=idx.files)
    assert any(e.file_path == "src/mytool/cli.py" and e.category == CLI_ENTRYPOINT for e in eps)
