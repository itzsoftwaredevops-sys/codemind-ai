"""Technical debt register and deterministic prioritization engine."""

from __future__ import annotations

from analysis_core.security.models import (
    FindingSeverity,
    NormalizedSecurityFinding,
    TechnicalDebtRecord,
)
from analysis_core.static_analysis.pipeline import StaticAnalysisResult

_SECURITY_WEIGHT: dict[FindingSeverity, tuple[int, str, float, float]] = {
    FindingSeverity.CRITICAL: (95, "CRITICAL", 2.0, 6.0),
    FindingSeverity.HIGH: (82, "HIGH", 1.5, 4.0),
    FindingSeverity.MEDIUM: (60, "MEDIUM", 1.0, 2.5),
    FindingSeverity.LOW: (35, "LOW", 0.5, 1.5),
    FindingSeverity.INFORMATIONAL: (20, "LOW", 0.5, 1.0),
}


def build_technical_debt_register(
    *,
    findings: list[NormalizedSecurityFinding],
    static_result: StaticAnalysisResult,
) -> list[TechnicalDebtRecord]:
    """Generate prioritized technical debt items with explicit estimated effort ranges."""
    items: list[TechnicalDebtRecord] = []

    # 1. Security & vulnerable dependency items
    for finding in findings:
        score, risk, min_h, max_h = _SECURITY_WEIGHT.get(
            finding.severity, (50, "MEDIUM", 1.0, 3.0)
        )
        cat = (
            "VULNERABLE_DEPENDENCY"
            if finding.category == "VULNERABLE_DEPENDENCY"
            else "SECURITY"
        )
        items.append(
            TechnicalDebtRecord(
                category=cat,
                title=finding.title,
                priority_score=score,
                risk_level=risk,
                file_path=finding.file_path,
                evidence_ref=(
                    f"{finding.file_path}:{finding.start_line} "
                    f"({finding.detection_source.value})"
                ),
                remediation_summary=finding.remediation,
                estimated_effort_min_hrs=min_h,
                estimated_effort_max_hrs=max_h,
                is_estimate=True,
            )
        )

    # 2. Circular dependency cycles
    for cycle in static_result.dependency_analysis.circular_dependencies[:20]:
        chain = " -> ".join(cycle)
        items.append(
            TechnicalDebtRecord(
                category="ARCHITECTURE_CYCLE",
                title=f"Circular module dependency ({len(cycle)} modules)",
                priority_score=76,
                risk_level="HIGH",
                file_path=cycle[0] if cycle else None,
                evidence_ref=chain,
                remediation_summary=(
                    "Extract shared interfaces into a lower-layer module to break the cycle."
                ),
                estimated_effort_min_hrs=2.0,
                estimated_effort_max_hrs=6.0,
                is_estimate=True,
            )
        )

    # 3. High-complexity or long functions
    for rec in static_result.quality_analysis.records:
        if rec.scope != "FUNCTION" or not rec.file_path or not rec.symbol_name:
            continue
        if rec.cyclomatic_complexity >= 10 or rec.loc >= 50 or rec.max_nesting >= 4:
            score = min(90, 45 + rec.cyclomatic_complexity * 2 + rec.max_nesting * 4)
            risk = "HIGH" if rec.cyclomatic_complexity >= 15 or rec.loc >= 80 else "MEDIUM"
            items.append(
                TechnicalDebtRecord(
                    category="COMPLEXITY",
                    title=f"High-complexity function: {rec.symbol_name}",
                    priority_score=score,
                    risk_level=risk,
                    file_path=rec.file_path,
                    evidence_ref=(
                        f"{rec.file_path} ({rec.symbol_name}: CC={rec.cyclomatic_complexity}, "
                        f"LOC={rec.loc}, nesting={rec.max_nesting})"
                    ),
                    remediation_summary=(
                        "Decompose nested branches into cohesive helper functions with unit tests."
                    ),
                    estimated_effort_min_hrs=1.5,
                    estimated_effort_max_hrs=4.0,
                    is_estimate=True,
                )
            )

    # 4. Highly coupled modules
    for hotspot in static_result.dependency_analysis.coupling_metrics:
        if hotspot.fan_out >= 8 or (
            hotspot.instability >= 0.85 and hotspot.fan_in + hotspot.fan_out >= 4
        ):
            items.append(
                TechnicalDebtRecord(
                    category="HIGH_COUPLING",
                    title=f"Highly coupled module: {hotspot.file_path}",
                    priority_score=62,
                    risk_level="MEDIUM",
                    file_path=hotspot.file_path,
                    evidence_ref=(
                        f"fan_in={hotspot.fan_in}, fan_out={hotspot.fan_out}, "
                        f"instability={hotspot.instability}"
                    ),
                    remediation_summary=(
                        "Introduce facade boundaries or DI to reduce outgoing module fan-out."
                    ),
                    estimated_effort_min_hrs=2.0,
                    estimated_effort_max_hrs=5.0,
                    is_estimate=True,
                )
            )

    # 5. Duplication blocks (contiguous merged spans)
    from analysis_core.static_analysis.metrics_analyzer import merge_duplication_blocks

    for dup in merge_duplication_blocks(static_result.quality_analysis.duplications)[:20]:
        items.append(
            TechnicalDebtRecord(
                category="DUPLICATION",
                title=f"Duplicated code block ({dup.line_count} normalized lines)",
                priority_score=50,
                risk_level="MEDIUM",
                file_path=dup.file_b,
                evidence_ref=f"{dup.file_a}:{dup.line_a} <-> {dup.file_b}:{dup.line_b}",
                remediation_summary="Extract repeated logic into a shared reusable module.",
                estimated_effort_min_hrs=1.0,
                estimated_effort_max_hrs=2.5,
                is_estimate=True,
            )
        )

    # 6. Heuristic unused declared direct dependencies
    for dep in static_result.dependency_analysis.declared_dependencies:
        if dep.is_unused_candidate:
            items.append(
                TechnicalDebtRecord(
                    category="UNUSED_DEPENDENCY",
                    title=f"Potentially unused dependency: {dep.name}",
                    priority_score=30,
                    risk_level="LOW",
                    file_path=dep.manifest_path,
                    evidence_ref=f"{dep.manifest_path} ({dep.ecosystem}: {dep.name})",
                    remediation_summary=(
                        "Verify whether the package is required at runtime/CLI; remove if obsolete."
                    ),
                    estimated_effort_min_hrs=0.25,
                    estimated_effort_max_hrs=1.0,
                    is_estimate=True,
                )
            )

    items.sort(key=lambda item: (-item.priority_score, item.category, item.title))
    return items
