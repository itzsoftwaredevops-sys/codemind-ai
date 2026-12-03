"""Static and heuristic change-impact blast radius analyzer over module dependency graphs."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

import networkx as nx

from analysis_core.recommendations.models import ChangeImpactResult, ImpactEdgeRef

_TEST_FILE_RE = re.compile(
    r"(^|/)(tests?|__tests__)/|(\.|_)(test|spec)\.(py|js|jsx|ts|tsx)$",
    re.IGNORECASE,
)


def analyze_change_impact(
    *,
    target_file: str,
    target_symbol: str | None = None,
    edges: Sequence[Mapping[str, Any]],
    all_files: Sequence[str],
    api_endpoints: Sequence[Mapping[str, Any]],
    security_findings: Sequence[Mapping[str, Any]],
) -> ChangeImpactResult:
    """Compute direct and transitive dependents when `target_file` is modified."""
    # Reverse dependency graph: edge u -> v in NetworkX means "changing u impacts v".
    # If persisted architecture/import edge states A imports B (source=A, target=B),
    # then modifying B impacts A => reverse edge B -> A.
    impact_graph: nx.DiGraph = nx.DiGraph()
    forward_graph: nx.DiGraph = nx.DiGraph()
    for f in all_files:
        impact_graph.add_node(f)
        forward_graph.add_node(f)
    impact_graph.add_node(target_file)
    forward_graph.add_node(target_file)

    edge_lookup: dict[tuple[str, str], ImpactEdgeRef] = {}
    has_inferred = False
    for e in edges:
        src = str(e.get("source_file", ""))
        tgt = str(e.get("target_file", ""))
        if not src or not tgt or src == tgt:
            continue
        is_inf = bool(e.get("is_inferred", False))
        impact_graph.add_edge(tgt, src)
        forward_graph.add_edge(src, tgt)
        edge_lookup[(tgt, src)] = ImpactEdgeRef(
            source_file=src,
            target_file=tgt,
            edge_type=str(e.get("edge_type", "IMPORTS")),
            evidence_line=int(e.get("evidence_line", 1)),
            is_inferred=is_inf,
        )

    direct_dependents = sorted(impact_graph.successors(target_file))
    all_reachable = nx.descendants(impact_graph, target_file)
    transitive_dependents = sorted(all_reachable - set(direct_dependents))
    direct_dependencies = sorted(forward_graph.successors(target_file))

    impacted_set = {target_file, *direct_dependents, *transitive_dependents}
    relevant_edges: list[ImpactEdgeRef] = []
    for u in impacted_set:
        for v in impact_graph.successors(u):
            if v in impacted_set and (u, v) in edge_lookup:
                ref = edge_lookup[(u, v)]
                relevant_edges.append(ref)
                if ref.is_inferred:
                    has_inferred = True

    impacted_endpoints = [
        {
            "http_method": str(ep.get("http_method", "")),
            "route_path": str(ep.get("route_path", "")),
            "handler_name": str(ep.get("handler_name", "")),
            "file_path": str(ep.get("file_path", "")),
            "line_number": int(ep.get("line_number", 1)),
        }
        for ep in api_endpoints
        if str(ep.get("file_path", "")) in impacted_set
    ]

    related_findings = [
        {
            "title": str(f.get("title", "")),
            "severity": str(f.get("severity", "")),
            "file_path": str(f.get("file_path", "")),
            "start_line": int(f.get("start_line", 1)),
        }
        for f in security_findings
        if str(f.get("file_path", "")) in impacted_set
    ]

    target_stem = PurePosixPath(target_file).stem.lower()
    test_targets = sorted(
        {
            f
            for f in all_files
            if _TEST_FILE_RE.search(f)
            and (
                f in impacted_set
                or (
                    target_stem
                    and target_stem not in {"__init__", "index", "main"}
                    and target_stem in f.lower()
                )
            )
        }
    )

    score = min(
        100,
        15
        + len(direct_dependents) * 14
        + len(transitive_dependents) * 7
        + len(impacted_endpoints) * 10
        + len(related_findings) * 8,
    )
    if score >= 75:
        risk_level = "CRITICAL"
    elif score >= 50:
        risk_level = "HIGH"
    elif score >= 25:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    basis = (
        "AST-measured import graph combined with inferred heuristic references"
        if has_inferred
        else "Measured AST/CST import dependency graph edges"
    )
    sym_label = f" (`{target_symbol}`)" if target_symbol else ""
    summary = (
        f"Modifying `{target_file}`{sym_label} directly impacts "
        f"{len(direct_dependents)} module(s), transitively reaches "
        f"{len(transitive_dependents)} module(s), and touches "
        f"{len(impacted_endpoints)} API route(s) ({risk_level} risk, score {score}/100)."
    )

    return ChangeImpactResult(
        target_file=target_file,
        target_symbol=target_symbol,
        direct_dependents=direct_dependents,
        transitive_dependents=transitive_dependents,
        direct_dependencies=direct_dependencies,
        impact_edges=relevant_edges[:60],
        impacted_endpoints=impacted_endpoints[:30],
        related_security_findings=related_findings[:20],
        recommended_test_targets=test_targets[:20],
        impact_score=score,
        risk_level=risk_level,
        analysis_basis=basis,
        summary=summary,
    )
