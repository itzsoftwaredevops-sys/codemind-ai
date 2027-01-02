"""Stage 11B.11.1 unit tests for Python library, namespace, setup.py/cfg, and script detection."""

from __future__ import annotations

from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.static_analysis.entrypoint_analyzer import (
    CLI_ENTRYPOINT,
    DEVELOPMENT_SCRIPT,
    LIBRARY_EXPORT,
    PACKAGE_INITIALIZER,
    detect_repository_entrypoints,
    select_representative_metadata_files,
)


def test_src_layout_python_library_outranks_scripts_and_tests(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo-lib"\n\n[tool.setuptools.packages.find]\nwhere = ["src"]\n',
        encoding="utf-8",
    )
    pkg = tmp_path / "src" / "demo_lib"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text('from .core import run\n__all__ = ["run"]\n', encoding="utf-8")
    (pkg / "core.py").write_text("def run(): return 1\n", encoding="utf-8")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "release.py").write_text(
        'if __name__ == "__main__":\n    print("release")\n', encoding="utf-8"
    )

    idx = index_repository(tmp_path)
    eps = detect_repository_entrypoints(repo_root=tmp_path, indexed_files=idx.files)
    by_path = {e.file_path: e for e in eps}

    assert by_path["src/demo_lib/__init__.py"].category == LIBRARY_EXPORT
    assert by_path["scripts/release.py"].category == DEVELOPMENT_SCRIPT
    assert by_path["src/demo_lib/__init__.py"].priority_rank < (
        by_path["scripts/release.py"].priority_rank
    )

    bounds = {f.path: max(1, f.line_count) for f in idx.files}
    ranked_eps, rep = select_representative_metadata_files(
        file_line_bounds=bounds,
        structural_context={
            "entrypoints": [{"file_path": e.file_path, "category": e.category} for e in eps]
        },
        question="List the files inside this repository structure.",
    )
    assert ranked_eps[0] == "src/demo_lib/__init__.py"
    assert rep[0] == "src/demo_lib/__init__.py"
    assert "scripts/release.py" not in ranked_eps


def test_flat_library_namespace_package_and_setup_cfg_cli(tmp_path: Path) -> None:
    (tmp_path / "setup.cfg").write_text(
        "[metadata]\nname = mypkg\n\n"
        "[options.entry_points]\nconsole_scripts =\n    mypkg-cli = mypkg.cli:main\n",
        encoding="utf-8",
    )
    pkg = tmp_path / "mypkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "cli.py").write_text("def main(): pass\n", encoding="utf-8")
    ns = tmp_path / "src" / "ns_pkg"
    ns.mkdir(parents=True)
    (ns / "mod.py").write_text("VALUE = 1\n", encoding="utf-8")
    plain = tmp_path / "util_pkg"
    plain.mkdir()
    (plain / "__init__.py").write_text("", encoding="utf-8")

    idx = index_repository(tmp_path)
    eps = detect_repository_entrypoints(repo_root=tmp_path, indexed_files=idx.files)
    by_path = {e.file_path: e for e in eps}

    assert by_path["mypkg/__init__.py"].category == LIBRARY_EXPORT
    assert by_path["mypkg/cli.py"].category == CLI_ENTRYPOINT
    assert by_path["src/ns_pkg/mod.py"].category == LIBRARY_EXPORT
    assert by_path["util_pkg/__init__.py"].category == PACKAGE_INITIALIZER


def test_static_setup_py_parsed_without_execution(tmp_path: Path) -> None:
    (tmp_path / "setup.py").write_text(
        "from setuptools import setup\n"
        "raise RuntimeError('MUST NOT EXECUTE')\n"
        "setup(name='safe_lib', packages=['safe_lib'])\n",
        encoding="utf-8",
    )
    pkg = tmp_path / "safe_lib"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("# library\n", encoding="utf-8")

    idx = index_repository(tmp_path)
    eps = detect_repository_entrypoints(repo_root=tmp_path, indexed_files=idx.files)
    by_path = {e.file_path: e for e in eps}
    assert by_path["safe_lib/__init__.py"].category == LIBRARY_EXPORT


def test_pyproject_setuptools_list_packages_and_package_dir(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "pluggy"\n\n'
        '[tool.setuptools]\npackages = ["pluggy"]\npackage-dir = {"" = "src"}\n',
        encoding="utf-8",
    )
    pkg = tmp_path / "src" / "pluggy"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text('__all__ = ["PluginManager"]\n', encoding="utf-8")
    (pkg / "_manager.py").write_text("class PluginManager: pass\n", encoding="utf-8")

    idx = index_repository(tmp_path)
    eps = detect_repository_entrypoints(repo_root=tmp_path, indexed_files=idx.files)
    by_path = {e.file_path: e for e in eps}
    assert by_path["src/pluggy/__init__.py"].category == LIBRARY_EXPORT
