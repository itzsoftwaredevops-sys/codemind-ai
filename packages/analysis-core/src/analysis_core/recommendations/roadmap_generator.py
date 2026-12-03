"""Sequenced modernization roadmap builder combining security, tests, refactoring, and debt."""

from __future__ import annotations

from collections.abc import Sequence

from analysis_core.recommendations.models import (
    ModernizationRoadmap,
    ModernizationWave,
    RefactoringRecommendationRecord,
    RoadmapStepItem,
    TestRecommendationRecord,
)
from analysis_core.security.models import TechnicalDebtRecord


def build_modernization_roadmap(
    *,
    project_name: str,
    refactorings: Sequence[RefactoringRecommendationRecord],
    test_gaps: Sequence[TestRecommendationRecord],
    debt_items: Sequence[TechnicalDebtRecord],
    inferred_db_relationships_count: int = 0,
) -> ModernizationRoadmap:
    """Build a 4-wave incremental modernization roadmap with transparent effort estimates."""
    wave1_items: list[RoadmapStepItem] = []
    for item in debt_items:
        if item.category in {"SECURITY", "VULNERABLE_DEPENDENCY"}:
            wave1_items.append(
                RoadmapStepItem(
                    item_type=item.category,
                    title=item.title,
                    file_path=item.file_path,
                    priority_score=item.priority_score,
                    rationale=item.remediation_summary,
                    estimated_min_hrs=item.estimated_effort_min_hrs,
                    estimated_max_hrs=item.estimated_effort_max_hrs,
                    is_estimate=True,
                )
            )
    if not wave1_items:
        for rec in refactorings:
            if rec.category == "SECURITY_HARDENING":
                wave1_items.append(
                    RoadmapStepItem(
                        item_type="SECURITY_HARDENING",
                        title=rec.title,
                        file_path=rec.file_path,
                        priority_score=rec.priority_score,
                        rationale=rec.proposed_change,
                        estimated_min_hrs=1.0,
                        estimated_max_hrs=3.0,
                        is_estimate=True,
                    )
                )

    wave2_items = [
        RoadmapStepItem(
            item_type="TESTING_GAP",
            title=f"Add automated tests for `{gap.target_symbol or gap.target_file}`",
            file_path=gap.target_file,
            priority_score=gap.priority_score,
            rationale=gap.reason,
            estimated_min_hrs=1.0,
            estimated_max_hrs=2.5,
            is_estimate=True,
        )
        for gap in test_gaps[:10]
    ]

    wave3_items: list[RoadmapStepItem] = []
    for rec in refactorings:
        if rec.category in {"CIRCULAR_DEPENDENCY", "HIGH_COUPLING", "COMPLEXITY_DECOMPOSITION"}:
            wave3_items.append(
                RoadmapStepItem(
                    item_type=rec.category,
                    title=rec.title,
                    file_path=rec.file_path,
                    priority_score=rec.priority_score,
                    rationale=rec.proposed_change,
                    estimated_min_hrs=2.0 if rec.category == "CIRCULAR_DEPENDENCY" else 1.5,
                    estimated_max_hrs=5.0 if rec.category == "CIRCULAR_DEPENDENCY" else 4.0,
                    is_estimate=True,
                )
            )

    wave4_items: list[RoadmapStepItem] = []
    for rec in refactorings:
        if rec.category == "DUPLICATION":
            wave4_items.append(
                RoadmapStepItem(
                    item_type="DUPLICATION",
                    title=rec.title,
                    file_path=rec.file_path,
                    priority_score=rec.priority_score,
                    rationale=rec.proposed_change,
                    estimated_min_hrs=0.5,
                    estimated_max_hrs=2.0,
                    is_estimate=True,
                )
            )
    for debt in debt_items:
        if debt.category in {"UNUSED_DEPENDENCY", "DUPLICATION"} and len(wave4_items) < 12:
            wave4_items.append(
                RoadmapStepItem(
                    item_type=debt.category,
                    title=debt.title,
                    file_path=debt.file_path,
                    priority_score=debt.priority_score,
                    rationale=debt.remediation_summary,
                    estimated_min_hrs=debt.estimated_effort_min_hrs,
                    estimated_max_hrs=debt.estimated_effort_max_hrs,
                    is_estimate=True,
                )
            )
    if inferred_db_relationships_count > 0:
        wave4_items.append(
            RoadmapStepItem(
                item_type="SCHEMA_CONSTRAINTS",
                title=(
                    f"Promote {inferred_db_relationships_count} heuristic FK reference(s) "
                    "to explicit foreign-key constraints"
                ),
                file_path=None,
                priority_score=55,
                rationale=(
                    "Naming-convention foreign keys should be validated and enforced at the "
                    "ORM/SQL DDL layer to guarantee referential integrity."
                ),
                estimated_min_hrs=1.0,
                estimated_max_hrs=3.0,
                is_estimate=True,
            )
        )

    specs = [
        (
            1,
            "Wave 1 — Security & Dependency Stabilization",
            "Remediate high-risk vulnerabilities, secret exposure, and vulnerable packages first.",
            "CRITICAL",
            wave1_items[:12],
        ),
        (
            2,
            "Wave 2 — Regression Test Harness Coverage",
            "Add unit and endpoint tests around untested high-complexity paths before edits.",
            "HIGH",
            wave2_items,
        ),
        (
            3,
            "Wave 3 — Architecture Decoupling & Complexity Refactoring",
            "Break import cycles, isolate coupled facades, and decompose complex functions.",
            "MEDIUM",
            wave3_items[:12],
        ),
        (
            4,
            "Wave 4 — Duplication Cleanup & Schema Hardening",
            "Consolidate duplicate code, prune unused packages, and enforce FK constraints.",
            "LOW",
            wave4_items[:12],
        ),
    ]

    waves: list[ModernizationWave] = []
    for num, name, obj, prio, items in specs:
        min_h = round(sum(i.estimated_min_hrs for i in items), 1)
        max_h = round(sum(i.estimated_max_hrs for i in items), 1)
        waves.append(
            ModernizationWave(
                wave_number=num,
                name=name,
                objective=obj,
                priority=prio,
                estimated_min_hrs=min_h,
                estimated_max_hrs=max_h,
                items=items,
            )
        )

    total_min = round(sum(w.estimated_min_hrs for w in waves), 1)
    total_max = round(sum(w.estimated_max_hrs for w in waves), 1)
    total_actions = sum(len(w.items) for w in waves)

    md_lines = [
        f"# Modernization Roadmap — {project_name}",
        "",
        (
            f"**Summary:** {total_actions} prioritized modernization work items across 4 waves "
            f"(estimated {total_min}-{total_max} engineering hours; **heuristic estimates**)."
        ),
        "",
    ]
    for w in waves:
        md_lines.append(
            f"## {w.name} ({w.priority} · Est. {w.estimated_min_hrs}-{w.estimated_max_hrs} hrs)"
        )
        md_lines.append(w.objective)
        if not w.items:
            md_lines.append("- No issues triggered in this wave for the current snapshot.")
        else:
            for step in w.items:
                loc = f" (`{step.file_path}`)" if step.file_path else ""
                md_lines.append(
                    f"- **[{step.item_type}]** {step.title}{loc} — "
                    f"Est. {step.estimated_min_hrs}-{step.estimated_max_hrs}h: {step.rationale}"
                )
        md_lines.append("")

    return ModernizationRoadmap(
        project_name=project_name,
        summary=(
            f"Sequenced {total_actions} modernization actions into 4 risk-ordered waves "
            f"(estimated {total_min}-{total_max} hrs total)."
        ),
        total_estimated_min_hrs=total_min,
        total_estimated_max_hrs=total_max,
        is_estimate=True,
        waves=waves,
        markdown="\n".join(md_lines),
    )
