"""Evidence-backed refactoring recommendation generator."""

from __future__ import annotations

from analysis_core.recommendations.models import RefactoringRecommendationRecord
from analysis_core.security.models import FindingSeverity, NormalizedSecurityFinding
from analysis_core.static_analysis.metrics_analyzer import merge_duplication_blocks
from analysis_core.static_analysis.pipeline import StaticAnalysisResult

_SEC_PRIORITY: dict[FindingSeverity, int] = {
    FindingSeverity.CRITICAL: 96,
    FindingSeverity.HIGH: 85,
    FindingSeverity.MEDIUM: 64,
    FindingSeverity.LOW: 42,
    FindingSeverity.INFORMATIONAL: 25,
}


def generate_refactoring_recommendations(
    *,
    static_result: StaticAnalysisResult,
    security_findings: list[NormalizedSecurityFinding],
) -> list[RefactoringRecommendationRecord]:
    """Produce deterministic, evidence-backed refactoring suggestions sorted by priority."""
    recs: list[RefactoringRecommendationRecord] = []
    seen_keys: set[tuple[str, str, int]] = set()

    # Map function spans from parsed symbols so line ranges are exact
    symbol_spans: dict[tuple[str, str], tuple[int, int]] = {}
    for parse_res in static_result.parse_results:
        for sym in parse_res.symbols:
            symbol_spans[(parse_res.file_path, sym.qualified_name)] = (
                sym.start_line,
                sym.end_line,
            )

    # 1. Complexity & deep nesting decomposition
    for rec in static_result.quality_analysis.records:
        if rec.scope != "FUNCTION" or not rec.file_path or not rec.symbol_name:
            continue
        if rec.cyclomatic_complexity >= 8 or rec.max_nesting >= 4 or rec.loc >= 50:
            s_line, e_line = symbol_spans.get(
                (rec.file_path, rec.symbol_name), (1, max(1, rec.loc))
            )
            key = ("COMPLEXITY_DECOMPOSITION", rec.file_path, s_line)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            score = min(92, 42 + rec.cyclomatic_complexity * 3 + rec.max_nesting * 4)
            recs.append(
                RefactoringRecommendationRecord(
                    title=f"Decompose complex function `{rec.symbol_name}`",
                    category="COMPLEXITY_DECOMPOSITION",
                    file_path=rec.file_path,
                    start_line=s_line,
                    end_line=e_line,
                    problem_statement=(
                        f"Function `{rec.symbol_name}` exhibits elevated structural complexity "
                        f"(cyclomatic complexity={rec.cyclomatic_complexity}, max nesting="
                        f"{rec.max_nesting}, LOC={rec.loc}), increasing branch test burden."
                    ),
                    evidence=(
                        f"Measured AST/CST metrics in `{rec.file_path}` lines {s_line}-{e_line}: "
                        f"CC={rec.cyclomatic_complexity}, nesting={rec.max_nesting}, LOC={rec.loc}."
                    ),
                    proposed_change=(
                        "Apply early-return guard clauses to flatten nested conditionals and "
                        "extract cohesive validation/calculation helpers into pure functions."
                    ),
                    expected_benefit=(
                        "Reduces cognitive load, lowers per-function cyclomatic complexity, and "
                        "enables isolated unit testing of individual branches."
                    ),
                    risks=(
                        "Low to moderate: verify shared mutable state and error propagation "
                        "remain identical after helper extraction."
                    ),
                    priority_score=score,
                    is_ai_generated=False,
                )
            )

    # 2. Circular dependency resolution
    for cycle in static_result.dependency_analysis.circular_dependencies[:15]:
        if not cycle:
            continue
        primary = cycle[0]
        key = ("CIRCULAR_DEPENDENCY", primary, 1)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        chain = " -> ".join(cycle)
        recs.append(
            RefactoringRecommendationRecord(
                title=f"Break circular module dependency involving `{primary}`",
                category="CIRCULAR_DEPENDENCY",
                file_path=primary,
                start_line=1,
                end_line=1,
                problem_statement=(
                    f"Mutual import cycle detected across {len(cycle)} modules ({chain}), "
                    "creating tight bidirectional coupling and fragile initialization order."
                ),
                evidence=f"NetworkX internal import graph SCC cycle: {chain}.",
                proposed_change=(
                    "Extract shared contracts, DTOs, or interfaces into a lower-layer shared "
                    "module and invert one direction via dependency injection."
                ),
                expected_benefit=(
                    "Eliminates circular import risks, simplifies layering boundaries, and "
                    "isolates change impact."
                ),
                risks=(
                    "Moderate: moving types requires updating import paths across dependent "
                    "modules and test suites."
                ),
                priority_score=80,
                is_ai_generated=False,
            )
        )

    # 3. High coupling & instability
    for metric in static_result.dependency_analysis.coupling_metrics:
        if metric.fan_out >= 6 or metric.fan_in >= 6 or (
            metric.instability >= 0.85 and metric.fan_in + metric.fan_out >= 4
        ):
            key = ("HIGH_COUPLING", metric.file_path, 1)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            recs.append(
                RefactoringRecommendationRecord(
                    title=f"Reduce module coupling in `{metric.file_path}`",
                    category="HIGH_COUPLING",
                    file_path=metric.file_path,
                    start_line=1,
                    end_line=1,
                    problem_statement=(
                        f"Module `{metric.file_path}` has high dependency fan-out/fan-in "
                        f"(fan_in={metric.fan_in}, fan_out={metric.fan_out}, instability="
                        f"{metric.instability:.2f}), magnifying regression blast radius."
                    ),
                    evidence=(
                        f"NetworkX module graph metrics: fan_in={metric.fan_in}, "
                        f"fan_out={metric.fan_out}, instability={metric.instability:.2f}."
                    ),
                    proposed_change=(
                        "Split orchestrator responsibilities from domain rules using cohesive "
                        "service facades and explicit interface boundaries."
                    ),
                    expected_benefit=(
                        "Improves modularity, lowers change-impact radius, and supports parallel "
                        "feature evolution."
                    ),
                    risks="Moderate: verify backward compatibility for downstream callers.",
                    priority_score=68 if metric.fan_in + metric.fan_out >= 8 else 58,
                    is_ai_generated=False,
                )
            )

    # 4. Exact code duplication elimination (merged contiguous spans)
    merged_dups = merge_duplication_blocks(static_result.quality_analysis.duplications)
    for block in merged_dups[:15]:
        key = ("DUPLICATION", block.file_a, block.line_a)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        recs.append(
            RefactoringRecommendationRecord(
                title=f"Consolidate {block.line_count}-line duplicated block in `{block.file_a}`",
                category="DUPLICATION",
                file_path=block.file_a,
                start_line=block.line_a,
                end_line=block.line_a + max(1, block.line_count) - 1,
                problem_statement=(
                    f"Identical {block.line_count}-line code window appears in both "
                    f"`{block.file_a}` (line {block.line_a}) and `{block.file_b}` "
                    f"(line {block.line_b}), creating divergence risk during bug fixes."
                ),
                evidence=(
                    f"Duplicate block fingerprint between `{block.file_a}:{block.line_a}` and "
                    f"`{block.file_b}:{block.line_b}` ({block.line_count} lines)."
                ),
                proposed_change=(
                    "Extract a single parameterized helper function in an appropriate shared "
                    "module and invoke it from both call sites."
                ),
                expected_benefit="Single source of truth for behavior updates and fewer defects.",
                risks="Low: ensure subtle edge-case differences between both callers stay covered.",
                priority_score=56,
                is_ai_generated=False,
            )
        )

    # 5. Security hardening refactorings for top findings
    for finding in security_findings[:15]:
        if finding.severity not in {
            FindingSeverity.CRITICAL,
            FindingSeverity.HIGH,
            FindingSeverity.MEDIUM,
        }:
            continue
        key = ("SECURITY_HARDENING", finding.file_path, finding.start_line)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        recs.append(
            RefactoringRecommendationRecord(
                title=f"Security refactor: {finding.title}",
                category="SECURITY_HARDENING",
                file_path=finding.file_path,
                start_line=finding.start_line,
                end_line=finding.end_line,
                problem_statement=finding.explanation or finding.title,
                evidence=(
                    f"{finding.detection_source.value} rule `{finding.rule_id}` at "
                    f"`{finding.file_path}:{finding.start_line}` "
                    f"(severity={finding.severity.value})."
                ),
                proposed_change=finding.remediation,
                expected_benefit=(
                    f"Eliminates {finding.severity.value}-severity `{finding.category}` exposure."
                ),
                risks="Verify regression tests validate boundary behavior after hardening.",
                priority_score=_SEC_PRIORITY.get(finding.severity, 60),
                is_ai_generated=False,
            )
        )

    recs.sort(key=lambda r: (r.priority_score, -r.start_line), reverse=True)
    return recs[:60]
