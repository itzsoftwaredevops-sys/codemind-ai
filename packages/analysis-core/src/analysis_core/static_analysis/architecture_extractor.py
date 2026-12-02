"""Evidence-backed architectural node and edge extraction from parsed ASTs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath

from language_adapters.models import FileParseResult

from analysis_core.static_analysis.dependency_analyzer import DependencyAnalysisResult


@dataclass(frozen=True)
class ArchitectureNodeRecord:
    """Architectural module/component/service node backed by file evidence."""

    file_path: str
    node_type: str
    name: str
    qualified_name: str
    layer: str
    evidence_source: str
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ArchitectureEdgeRecord:
    """Traceable architectural dependency edge backed by a real import statement."""

    source_file: str
    target_file: str
    edge_type: str
    evidence_file: str
    evidence_line: int
    is_inferred: bool = False
    confidence: float = 1.0


def _classify_module(parsed: FileParseResult) -> tuple[str, str]:
    path_lower = parsed.file_path.lower()
    stem = PurePosixPath(parsed.file_path).stem.lower()
    decorators = " ".join(d.lower() for s in parsed.symbols for d in s.decorators)

    if stem in {"main", "app", "server", "index", "manage"} and "/" not in parsed.file_path:
        return "ENTRYPOINT", "API"
    if (
        "/routers/" in path_lower
        or "/routes/" in path_lower
        or "router." in decorators
        or "app.get" in decorators
        or "app.post" in decorators
    ):
        return "ROUTE", "API"
    if "/controllers/" in path_lower or "controller" in stem:
        return "CONTROLLER", "API"
    if "/services/" in path_lower or "service" in stem:
        return "SERVICE", "APPLICATION"
    if "/models/" in path_lower or "/entities/" in path_lower or "schema" in stem:
        return "MODEL", "DATA"
    if "/components/" in path_lower or parsed.file_path.endswith((".tsx", ".jsx")):
        return "COMPONENT", "PRESENTATION"
    if "/app/" in path_lower and stem in {"page", "layout"}:
        return "COMPONENT", "PRESENTATION"
    return "MODULE", "CORE"


def extract_architecture(
    *,
    parse_results: list[FileParseResult],
    dependency_result: DependencyAnalysisResult,
) -> tuple[list[ArchitectureNodeRecord], list[ArchitectureEdgeRecord]]:
    """Build architecture nodes and edges strictly from parsed files and import edges."""
    nodes: list[ArchitectureNodeRecord] = []
    for parsed in parse_results:
        node_type, layer = _classify_module(parsed)
        name = PurePosixPath(parsed.file_path).name
        nodes.append(
            ArchitectureNodeRecord(
                file_path=parsed.file_path,
                node_type=node_type,
                name=name,
                qualified_name=parsed.file_path,
                layer=layer,
                evidence_source="AST",
                metadata={
                    "language": parsed.language,
                    "symbol_count": len(parsed.symbols),
                    "loc": parsed.loc,
                },
            )
        )

    edges = [
        ArchitectureEdgeRecord(
            source_file=edge.source_file,
            target_file=edge.target_file,
            edge_type="IMPORTS",
            evidence_file=edge.source_file,
            evidence_line=edge.line_number,
            is_inferred=False,
            confidence=1.0,
        )
        for edge in dependency_result.internal_edges
    ]
    return nodes, edges
