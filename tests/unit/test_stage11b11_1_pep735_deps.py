"""Stage 11B.11.1 unit tests for PEP 735 [dependency-groups] static parsing."""

from __future__ import annotations

from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.static_analysis.dependency_analyzer import analyze_dependencies


def test_pep735_named_groups_include_normalization_and_non_runtime_invariant(
    tmp_path: Path,
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """
[project]
name = "demo"
dependencies = ["httpx>=0.27"]

[dependency-groups]
test_suite = ["pytest>=8.0", "coverage[toml]>=7.0; python_version >= '3.12'"]
docs = ["mkdocs>=1.6"]
dev = [{include-group = "test-suite"}, {include-group = "docs"}, "ruff>=0.9"]
custom_tools = ["rich>=13.0"]
""",
        encoding="utf-8",
    )
    idx = index_repository(tmp_path)
    res = analyze_dependencies(repo_root=tmp_path, indexed_files=idx.files, parse_results=[])
    by_canon = {d.canonical_name: d for d in res.declared_dependencies}

    # Runtime dependency stays DIRECT/RUNTIME
    assert by_canon["httpx"].dependency_type == "DIRECT"
    assert by_canon["httpx"].category == "RUNTIME"

    # PEP 735 groups are NEVER promoted to DIRECT/RUNTIME
    assert by_canon["pytest"].dependency_type == "DEV"
    assert by_canon["pytest"].category == "DEV"
    assert by_canon["coverage"].dependency_type == "DEV"
    assert by_canon["mkdocs"].dependency_type == "DEV"
    assert by_canon["ruff"].dependency_type == "DEV"
    assert by_canon["custom-tools" if "custom-tools" in by_canon else "rich"].dependency_type == (
        "OPTIONAL"
    )
    assert by_canon["rich"].category == "DEPENDENCY_GROUP"
    assert by_canon["rich"].dependency_group == "custom_tools"


def test_pep735_circular_missing_conflict_and_invalid_entries(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        """
[dependency-groups]
a = [{include-group = "b"}, "foo>=1.0"]
b = [{include-group = "a"}, {include-group = "missing"}, "foo>=2.0", 42, {bad = "x"}]
bad_group = "not-a-list"
""",
        encoding="utf-8",
    )
    idx = index_repository(tmp_path)
    res = analyze_dependencies(repo_root=tmp_path, indexed_files=idx.files, parse_results=[])
    lims = "\n".join(res.parsing_limitations)
    assert "circular PEP 735 group inclusion" in lims
    assert "missing group 'missing'" in lims
    assert "conflicting PEP 735 constraints" in lims
    assert "invalid PEP 735 entry type" in lims
    assert "unsupported PEP 735 entry" in lims
    assert "must be a list" in lims


def test_pep735_malformed_toml_does_not_crash(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[dependency-groups\nbroken", encoding="utf-8")
    idx = index_repository(tmp_path)
    res = analyze_dependencies(repo_root=tmp_path, indexed_files=idx.files, parse_results=[])
    assert any("failed to parse TOML" in m for m in res.parsing_limitations)

