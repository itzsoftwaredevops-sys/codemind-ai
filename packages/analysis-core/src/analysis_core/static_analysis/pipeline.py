"""Unified static analysis orchestrator combining adapters, dependencies, metrics, and arch."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from language_adapters import AdapterRegistry, FileParseResult, default_registry

from analysis_core.ingestion.indexer import IndexedFile
from analysis_core.static_analysis.architecture_extractor import (
    ArchitectureEdgeRecord,
    ArchitectureNodeRecord,
    extract_architecture,
)
from analysis_core.static_analysis.dependency_analyzer import (
    DependencyAnalysisResult,
    analyze_dependencies,
)
from analysis_core.static_analysis.entrypoint_analyzer import (
    EntrypointCandidate,
    detect_repository_entrypoints,
)
from analysis_core.static_analysis.metrics_analyzer import (
    QualityAnalysisResult,
    analyze_quality_metrics,
)


@dataclass
class StaticAnalysisResult:
    """Complete Phase 3 static analysis payload for a repository snapshot."""

    parse_results: list[FileParseResult] = field(default_factory=list)
    dependency_analysis: DependencyAnalysisResult = field(default_factory=DependencyAnalysisResult)
    quality_analysis: QualityAnalysisResult = field(default_factory=QualityAnalysisResult)
    architecture_nodes: list[ArchitectureNodeRecord] = field(default_factory=list)
    architecture_edges: list[ArchitectureEdgeRecord] = field(default_factory=list)
    entrypoints: list[EntrypointCandidate] = field(default_factory=list)
    parsed_file_count: int = 0
    skipped_unsupported_count: int = 0


def run_static_analysis(
    *,
    repo_root: Path,
    indexed_files: list[IndexedFile],
    registry: AdapterRegistry | None = None,
) -> StaticAnalysisResult:
    """Parse supported source files statically and extract dependencies, metrics, and arch."""
    active_registry = registry or default_registry()
    parse_results: list[FileParseResult] = []
    skipped = 0

    for item in indexed_files:
        if item.is_ignored or item.is_binary:
            continue
        adapter = active_registry.resolve(item.path)
        if adapter is None:
            skipped += 1
            continue
        if item.size_bytes > 1_048_576:
            skipped += 1
            continue
        try:
            source_text = (repo_root / item.path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            skipped += 1
            continue
        parse_results.append(adapter.parse_file(item.path, source_text))

    dep_result = analyze_dependencies(
        repo_root=repo_root,
        indexed_files=indexed_files,
        parse_results=parse_results,
    )
    quality_result = analyze_quality_metrics(
        repo_root=repo_root,
        parse_results=parse_results,
    )
    arch_nodes, arch_edges = extract_architecture(
        parse_results=parse_results,
        dependency_result=dep_result,
    )
    entrypoints = detect_repository_entrypoints(
        repo_root=repo_root,
        indexed_files=indexed_files,
    )

    return StaticAnalysisResult(
        parse_results=parse_results,
        dependency_analysis=dep_result,
        quality_analysis=quality_result,
        architecture_nodes=arch_nodes,
        architecture_edges=arch_edges,
        entrypoints=entrypoints,
        parsed_file_count=len(parse_results),
        skipped_unsupported_count=skipped,
    )
