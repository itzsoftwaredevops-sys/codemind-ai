"""13-section software engineering assessment report builder and Web/Markdown/PDF exporters."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from fpdf import FPDF


def _pdf_safe_text(value: str) -> str:
    """Normalize text for Latin-1 standard PDF fonts without losing readability."""
    normalized = (
        value.replace("—", "-")
        .replace("–", "-")
        .replace("→", "->")
        .replace("·", "*")
        .replace("•", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
    )
    return normalized.encode("latin-1", "replace").decode("latin-1")


def _section(
    *,
    number: int,
    title: str,
    classification: str,
    summary: str,
    highlights: list[str],
    metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "classification": classification,
        "summary": summary,
        "highlights": highlights,
        "metrics": metrics or {},
    }


def build_assessment_report_data(
    *,
    project_name: str,
    repository_name: str,
    analysis_run_id: str,
    source_type: str,
    default_branch: str,
    coverage_summary: Mapping[str, Any],
    languages: Sequence[Mapping[str, Any]],
    architecture_nodes: Sequence[Mapping[str, Any]],
    architecture_edges: Sequence[Mapping[str, Any]],
    dependencies: Sequence[Mapping[str, Any]],
    quality_metrics: Sequence[Mapping[str, Any]],
    security_findings: Sequence[Mapping[str, Any]],
    technical_debt: Sequence[Mapping[str, Any]],
    api_endpoints: Sequence[Mapping[str, Any]],
    database_entities: Sequence[Mapping[str, Any]],
    database_relationships: Sequence[Mapping[str, Any]],
    refactoring_recommendations: Sequence[Mapping[str, Any]],
    test_recommendations: Sequence[Mapping[str, Any]],
    roadmap: Mapping[str, Any] | None = None,
    ai_chunks_count: int = 0,
    ai_conversations_count: int = 0,
) -> dict[str, Any]:
    """Assemble the complete 13-section engineering assessment report payload."""
    static_sum = dict(coverage_summary.get("static_analysis") or {})
    sec_sum = dict(coverage_summary.get("security_scan") or {})
    api_sum = dict(coverage_summary.get("api_db_intelligence") or {})
    ai_sum = dict(coverage_summary.get("ai_indexing") or {})

    total_files = int(coverage_summary.get("total_files") or 0)
    analyzed_files = int(coverage_summary.get("analyzed_files") or 0)
    ignored_pruned = int(coverage_summary.get("ignored_directories_pruned") or 0)
    total_bytes = int(coverage_summary.get("total_bytes") or 0)
    frameworks = list(coverage_summary.get("frameworks") or [])
    manifests = list(coverage_summary.get("manifests") or [])

    open_findings = [
        f for f in security_findings if str(f.get("verification_status", "OPEN")) == "OPEN"
    ]
    sev_counts: dict[str, int] = {}
    for f in open_findings:
        sev = str(f.get("severity", "MEDIUM"))
        sev_counts[sev] = sev_counts.get(sev, 0) + 1

    maint_score = float(static_sum.get("heuristic_maintainability") or 100.0)
    total_loc = int(static_sum.get("total_loc") or 0)
    total_sloc = int(static_sum.get("total_sloc") or 0)
    avg_cc = float(static_sum.get("avg_complexity") or 1.0)
    max_cc = int(static_sum.get("max_complexity") or 1)
    dup_pct = float(static_sum.get("duplication_pct") or 0.0)
    cycles = list(static_sum.get("circular_dependencies") or [])

    declared_rels = sum(1 for r in database_relationships if bool(r.get("is_declared")))
    inferred_rels = len(database_relationships) - declared_rels

    min_debt_hrs = round(
        sum(float(d.get("estimated_effort_min_hrs") or 0.0) for d in technical_debt), 1
    )
    max_debt_hrs = round(
        sum(float(d.get("estimated_effort_max_hrs") or 0.0) for d in technical_debt), 1
    )

    crit_high_open = sev_counts.get("CRITICAL", 0) + sev_counts.get("HIGH", 0)
    health_verdict = (
        "ATTENTION_REQUIRED"
        if crit_high_open > 0 or len(cycles) > 0 or maint_score < 60
        else "MODERATE_DEBT"
        if len(technical_debt) > 3 or maint_score < 80
        else "HEALTHY"
    )

    # 1. Executive Overview
    s1 = _section(
        number=1,
        title="Executive Overview",
        classification="MIXED (Measured Metrics + Heuristic Verdict)",
        summary=(
            f"Repository `{repository_name}` inside project `{project_name}` ({source_type}, "
            f"branch `{default_branch}`) indexes {total_files} files ({total_loc} LOC) with "
            f"health verdict `{health_verdict}`."
        ),
        highlights=[
            f"Health verdict: {health_verdict} (maintainability={maint_score:.1f}/100)",
            (
                f"Open security findings: {len(open_findings)} "
                f"(CRITICAL={sev_counts.get('CRITICAL', 0)}, HIGH={sev_counts.get('HIGH', 0)})"
            ),
            (
                f"Technical debt backlog: {len(technical_debt)} items "
                f"(estimated {min_debt_hrs}-{max_debt_hrs} hrs)"
            ),
            f"API endpoints: {len(api_endpoints)} | Database entities: {len(database_entities)}",
        ],
        metrics={
            "health_verdict": health_verdict,
            "total_files": total_files,
            "total_loc": total_loc,
            "maintainability_score": maint_score,
            "open_security_findings": len(open_findings),
        },
    )

    # 2. Language & Framework Stack
    lang_highlights = [
        (
            f"{lang.get('language')}: {lang.get('file_count')} files "
            f"({lang.get('support_tier')} support tier)"
        )
        for lang in languages[:8]
    ] or ["No recognized source languages detected."]
    if frameworks:
        lang_highlights.append(
            "Detected frameworks: " + ", ".join(str(fw.get("name")) for fw in frameworks[:8])
        )
    s2 = _section(
        number=2,
        title="Detected Technology Stack & Language Coverage Matrix",
        classification="MEASURED",
        summary=(
            f"Detected {len(languages)} language family(ies), {len(frameworks)} framework(s), "
            f"and {len(manifests)} dependency/build manifest(s)."
        ),
        highlights=lang_highlights,
        metrics={"languages_count": len(languages), "frameworks_count": len(frameworks)},
    )

    # 3. Repository Size & Structural Summary
    s3 = _section(
        number=3,
        title="Repository Size & Structural Summary",
        classification="MEASURED",
        summary=(
            f"Indexed {total_files} source/manifest files ({analyzed_files} analyzed non-ignored, "
            f"{total_bytes:,} bytes total) with {total_loc} LOC / {total_sloc} SLOC."
        ),
        highlights=[
            f"Files parsed by AST/CST adapters: {static_sum.get('parsed_files', 0)}",
            (
                "Unsupported/skipped non-source files: "
                f"{static_sum.get('skipped_unsupported_files', 0)}"
            ),
            f"Ignored artifact paths skipped: {ignored_pruned}",
            (
                f"Extracted functions={static_sum.get('total_functions', 0)}, "
                f"classes={static_sum.get('total_classes', 0)}"
            ),
        ],
        metrics={"total_files": total_files, "total_loc": total_loc, "total_sloc": total_sloc},
    )

    # 4. Architecture & Dependency Graph Summary
    layer_counts: dict[str, int] = {}
    for n in architecture_nodes:
        lyr = str(n.get("layer", "CORE"))
        layer_counts[lyr] = layer_counts.get(lyr, 0) + 1
    inferred_edges = sum(1 for e in architecture_edges if bool(e.get("is_inferred")))
    s4 = _section(
        number=4,
        title="Architecture & Dependency Graph Summary",
        classification="MEASURED + INFERRED",
        summary=(
            f"Constructed {len(architecture_nodes)} architectural module nodes across layers and "
            f"{len(architecture_edges)} directed edges ({len(cycles)} circular import cycle(s))."
        ),
        highlights=[
            (
                "Layer distribution: "
                + (", ".join(f"{k}={v}" for k, v in sorted(layer_counts.items())) or "None")
            ),
            (
                f"Measured AST edges: {len(architecture_edges) - inferred_edges} | "
                f"Heuristic edges: {inferred_edges}"
            ),
            f"Max DAG dependency chain depth: {static_sum.get('max_dependency_depth', 0)}",
            f"Circular dependency cycles detected: {len(cycles)}",
        ],
        metrics={
            "nodes_count": len(architecture_nodes),
            "edges_count": len(architecture_edges),
            "cycles_count": len(cycles),
        },
    )

    # 5. Code Quality & Maintainability Assessment
    top_complex = sorted(
        [m for m in quality_metrics if str(m.get("scope")) == "FUNCTION"],
        key=lambda m: int(m.get("cyclomatic_complexity") or 1),
        reverse=True,
    )[:5]
    s5_highlights = [
        f"Average cyclomatic complexity: {avg_cc:.2f} | Max complexity: {max_cc}",
        (
            f"Measured code duplication: {dup_pct:.2f}% "
            f"({len(static_sum.get('duplication_blocks') or [])} block pair(s))"
        ),
        f"Heuristic maintainability index: {maint_score:.1f}/100",
    ]
    for fn in top_complex[:3]:
        s5_highlights.append(
            f"Hotspot `{fn.get('symbol_name')}`: "
            f"CC={fn.get('cyclomatic_complexity')}, LOC={fn.get('loc')}"
        )
    s5 = _section(
        number=5,
        title="Code Quality & Maintainability Assessment",
        classification="MIXED (Measured Complexity/Duplication + Heuristic Score)",
        summary=(
            f"Evaluated {len(quality_metrics)} quality metric records; average complexity is "
            f"{avg_cc:.2f} with {dup_pct:.2f}% duplication."
        ),
        highlights=s5_highlights,
        metrics={"avg_complexity": avg_cc, "max_complexity": max_cc, "duplication_pct": dup_pct},
    )

    # 6. Security Findings & Scanner Coverage
    scanners = list(sec_sum.get("scanners") or [])
    s6_highlights = [
        (
            f"Scanner `{s.get('scanner')}`: status={s.get('status')} "
            f"(findings={s.get('findings_count')})"
        )
        for s in scanners
    ]
    for f in open_findings[:4]:
        s6_highlights.append(
            f"[{f.get('severity')}] {f.get('title')} at {f.get('file_path')}:{f.get('start_line')}"
        )
    s6 = _section(
        number=6,
        title="Security Findings & Scanner Coverage Summary",
        classification="MEASURED (Scanner Outputs + Redacted Evidence)",
        summary=(
            f"Recorded {len(security_findings)} total finding(s) "
            f"({len(open_findings)} currently OPEN) with credentials redacted prior to storage."
        ),
        highlights=s6_highlights or ["No security findings detected across active scanners."],
        metrics={"total_findings": len(security_findings), "open_findings": len(open_findings)},
    )

    # 7. Dependency & Supply-Chain Inventory
    vuln_deps = [f for f in security_findings if str(f.get("category")) == "VULNERABLE_DEPENDENCY"]
    unused_cands = [d for d in dependencies if bool(d.get("is_unused_candidate"))]
    s7 = _section(
        number=7,
        title="Dependency & Supply-Chain Risk Inventory",
        classification="MIXED (Declared Manifests + Heuristic Unused Candidates)",
        summary=(
            f"Inventoried {len(dependencies)} manifest dependencies; flagged {len(vuln_deps)} "
            f"vulnerable dependency finding(s) and {len(unused_cands)} "
            "heuristic unused candidate(s)."
        ),
        highlights=[
            f"Total declared packages: {len(dependencies)}",
            f"Vulnerable dependency alerts: {len(vuln_deps)}",
            f"Heuristic unused candidates: {len(unused_cands)} "
            + (
                "(" + ", ".join(str(d.get("name")) for d in unused_cands[:5]) + ")"
                if unused_cands
                else ""
            ),
        ],
        metrics={"dependencies_count": len(dependencies), "unused_candidates": len(unused_cands)},
    )

    # 8. Technical Debt Register
    debt_highlights = [
        (
            f"Total debt items: {len(technical_debt)} "
            f"(Heuristic effort range: {min_debt_hrs}-{max_debt_hrs} hrs)"
        )
    ]
    for d in sorted(
        technical_debt, key=lambda x: int(x.get("priority_score") or 0), reverse=True
    )[:5]:
        debt_highlights.append(
            f"[{d.get('risk_level')} · score {d.get('priority_score')}] {d.get('title')} "
            f"(est. {d.get('estimated_effort_min_hrs')}-{d.get('estimated_effort_max_hrs')}h)"
        )
    s8 = _section(
        number=8,
        title="Technical Debt Prioritization Register",
        classification="HEURISTIC_ESTIMATE (is_estimate = true)",
        summary=(
            f"Prioritized {len(technical_debt)} technical debt items totaling an estimated "
            f"{min_debt_hrs}-{max_debt_hrs} engineering hours."
        ),
        highlights=debt_highlights,
        metrics={
            "debt_items": len(technical_debt),
            "min_hrs": min_debt_hrs,
            "max_hrs": max_debt_hrs,
        },
    )

    # 9. API Surface Intelligence
    auth_eps = sum(1 for ep in api_endpoints if bool(ep.get("auth_detected")))
    s9 = _section(
        number=9,
        title="API Surface Intelligence",
        classification="MEASURED (AST/Static Route Extraction)",
        summary=(
            f"Discovered {len(api_endpoints)} HTTP endpoint(s); "
            f"{auth_eps} exhibit explicit authentication decorators/dependencies."
        ),
        highlights=[
            f"{ep.get('http_method')} {ep.get('route_path')} -> {ep.get('handler_name')} "
            f"({ep.get('file_path')}:{ep.get('line_number')}, conf={ep.get('confidence')})"
            for ep in api_endpoints[:6]
        ]
        or ["No HTTP API endpoints extracted in this snapshot."],
        metrics={"api_endpoints_count": api_sum.get("api_endpoints_count", len(api_endpoints))},
    )

    # 10. Database Schema & Relationships
    s10 = _section(
        number=10,
        title="Database Schema & Relationship Intelligence",
        classification="MIXED (Declared ORM/DDL Schema + Heuristic Foreign Keys)",
        summary=(
            f"Extracted {len(database_entities)} database table/model entities and "
            f"{len(database_relationships)} relationships ({declared_rels} declared FK, "
            f"{inferred_rels} heuristic inferred)."
        ),
        highlights=[
            f"Table `{ent.get('table_name')}` ({ent.get('orm_source')}, {ent.get('file_path')})"
            for ent in database_entities[:6]
        ]
        or ["No database models or SQL DDL tables detected."],
        metrics={
            "entities_count": len(database_entities),
            "declared_relationships": declared_rels,
            "inferred_relationships": inferred_rels,
        },
    )

    # 11. AI Repository Indexing & Copilot Coverage
    s11 = _section(
        number=11,
        title="AI Repository Indexing & Copilot Coverage",
        classification="MEASURED (Telemetry)",
        summary=(
            f"Indexed {ai_chunks_count or ai_sum.get('chunks_indexed', 0)} redacted code chunks "
            f"into 1536-d vectors supporting {ai_conversations_count} Copilot conversation(s)."
        ),
        highlights=[
            f"Chunks indexed: {ai_chunks_count or ai_sum.get('chunks_indexed', 0)}",
            (
                f"Embedding model/mode: {ai_sum.get('embedding_provider', 'LOCAL_FEATURE_HASH')} "
                f"(dim={ai_sum.get('embedding_dim', 1536)})"
            ),
            f"Recorded project Copilot threads: {ai_conversations_count}",
        ],
        metrics={"chunks_indexed": ai_chunks_count, "conversations_count": ai_conversations_count},
    )

    # 12. Engineering & Testing Recommendations
    s12_highlights: list[str] = [
        f"Refactoring recommendations: {len(refactoring_recommendations)}",
        f"Testing gap alerts with starter scaffolds: {len(test_recommendations)}",
    ]
    for rec in refactoring_recommendations[:3]:
        s12_highlights.append(
            f"[Refactor · {rec.get('category')}] {rec.get('title')} ({rec.get('file_path')})"
        )
    for gap in test_recommendations[:3]:
        tgt = gap.get("target_symbol") or gap.get("target_file")
        s12_highlights.append(f"[Test Gap] `{tgt}`: {gap.get('reason')}")
    s12 = _section(
        number=12,
        title="Evidence-Backed Engineering & Testing Recommendations",
        classification="EVIDENCE_BACKED + HEURISTIC_SCAFFOLD",
        summary=(
            f"Generated {len(refactoring_recommendations)} refactoring plan(s) and "
            f"{len(test_recommendations)} testing gap scaffold(s)."
        ),
        highlights=s12_highlights,
        metrics={
            "refactoring_count": len(refactoring_recommendations),
            "testing_gaps_count": len(test_recommendations),
        },
    )

    # 13. Modernization Roadmap
    waves = list((roadmap or {}).get("waves") or [])
    r_min = float((roadmap or {}).get("total_estimated_min_hrs") or min_debt_hrs)
    r_max = float((roadmap or {}).get("total_estimated_max_hrs") or max_debt_hrs)
    s13_highlights = [
        f"{w.get('name')} [{w.get('priority')}]: {len(w.get('items') or [])} item(s), "
        f"Est. {w.get('estimated_min_hrs')}-{w.get('estimated_max_hrs')}h"
        for w in waves
    ] or ["No modernization waves required for this repository."]
    s13 = _section(
        number=13,
        title="Sequenced Modernization Roadmap & Action Plan",
        classification="HEURISTIC_ESTIMATE (is_estimate = true)",
        summary=(
            f"4-wave modernization strategy estimating {r_min}-{r_max} total engineering hours."
        ),
        highlights=s13_highlights,
        metrics={"waves_count": len(waves), "total_min_hrs": r_min, "total_max_hrs": r_max},
    )

    sections = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13]
    return {
        "title": f"CODEMIND AI Engineering Assessment — {project_name}",
        "project_name": project_name,
        "repository_name": repository_name,
        "analysis_run_id": analysis_run_id,
        "generated_at": datetime.now(UTC).isoformat(),
        "health_verdict": health_verdict,
        "sections": sections,
    }


def render_assessment_markdown(report_data: Mapping[str, Any]) -> str:
    """Render the 13-section assessment report as structured Markdown."""
    lines: list[str] = [
        f"# {report_data['title']}",
        "",
        f"- **Repository:** `{report_data['repository_name']}`",
        f"- **Analysis Run ID:** `{report_data['analysis_run_id']}`",
        f"- **Overall Health Verdict:** `{report_data['health_verdict']}`",
        f"- **Generated At:** {report_data['generated_at']}",
        "",
        "---",
        "",
    ]
    for sec in report_data.get("sections", []):
        lines.append(f"## {sec['number']}. {sec['title']}")
        lines.append(f"*Data Basis: {sec['classification']}*")
        lines.append("")
        lines.append(str(sec["summary"]))
        lines.append("")
        for item in sec.get("highlights", []):
            lines.append(f"- {item}")
        lines.append("")
    return "\n".join(lines)


class _AssessmentPDF(FPDF):
    """Editorial white-page PDF layout with dark text, gold rule, and page numbering."""

    def __init__(self, report_title: str, run_id: str) -> None:
        super().__init__()
        self._report_title = _pdf_safe_text(report_title)
        self._run_short = _pdf_safe_text(run_id[:8])
        self.alias_nb_pages()

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", style="B", size=8)
        self.set_text_color(74, 77, 85)
        self.cell(0, 5, f"CODEMIND AI  |  {self._report_title}  (Run {self._run_short})", align="L")
        self.ln(6)
        self.set_draw_color(184, 138, 56)
        self.set_line_width(0.35)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(4)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_draw_color(218, 220, 224)
        self.set_line_width(0.25)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(2)
        self.set_font("Helvetica", size=8)
        self.set_text_color(95, 99, 108)
        self.cell(0, 5, "CODEMIND AI - Engineering Assessment (Confidential)", align="L")
        self.cell(0, 5, f"Page {self.page_no()}/{{nb}}", align="R")


def render_assessment_pdf_bytes(report_data: Mapping[str, Any]) -> bytes:
    """Render the 13-section engineering assessment report as a white-page editorial PDF."""
    title = str(report_data.get("title", "CODEMIND AI Engineering Assessment"))
    run_id = str(report_data.get("analysis_run_id", "unknown"))
    pdf = _AssessmentPDF(report_title=title, run_id=run_id)
    pdf.set_margins(15, 16, 15)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Editorial cover header band on white paper
    pdf.set_font("Helvetica", style="B", size=9)
    pdf.set_text_color(142, 101, 28)
    pdf.cell(
        0,
        5,
        "CODEMIND AI  *  ENGINEERING ASSESSMENT REPORT",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(1)

    pdf.set_font("Helvetica", style="B", size=17)
    pdf.set_text_color(20, 21, 24)
    pdf.multi_cell(0, 8, _pdf_safe_text(title))
    pdf.ln(2)

    pdf.set_draw_color(184, 138, 56)
    pdf.set_line_width(0.8)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(4)

    # Compact scope metadata table block
    pdf.set_fill_color(246, 246, 248)
    pdf.set_draw_color(218, 220, 224)
    pdf.set_line_width(0.25)
    pdf.set_font("Helvetica", size=9)
    pdf.set_text_color(45, 48, 54)
    meta_lines = [
        (
            f"Repository: {report_data.get('repository_name', 'Unknown')}   |   "
            f"Branch: {report_data.get('default_branch', 'main')}   |   "
            f"Source: {report_data.get('source_type', 'ZIP')}"
        ),
        (
            f"Analysis Run: {run_id}   |   "
            f"Run Status: {report_data.get('run_status', 'COMPLETED')}   |   "
            f"Verdict: {report_data.get('health_verdict', 'UNKNOWN')}"
        ),
        f"Generated At: {report_data.get('generated_at', '')}",
    ]
    for line in meta_lines:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, 5.2, _pdf_safe_text(line), fill=True)
    pdf.ln(3)

    # Explicit limitation notice if partial run or external scanners unavailable
    scanners = list(report_data.get("scanner_coverage") or [])
    unavailable = [
        str(s.get("scanner", "UNKNOWN"))
        for s in scanners
        if isinstance(s, Mapping) and str(s.get("status", "")).upper() != "EXECUTED"
    ]
    run_status = str(report_data.get("run_status", "COMPLETED")).upper()
    if run_status != "COMPLETED" or unavailable:
        notes: list[str] = []
        if run_status != "COMPLETED":
            notes.append(f"Run status is {run_status} (partial snapshot).")
        if unavailable:
            notes.append(f"Unavailable or unexecuted scanners: {', '.join(unavailable)}.")
        notes.append("Missing scanner coverage must not be interpreted as zero risk.")
        pdf.set_fill_color(255, 248, 236)
        pdf.set_text_color(120, 74, 15)
        pdf.set_font("Helvetica", style="B", size=8.5)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(0, 5, _pdf_safe_text("SCOPE & LIMITATIONS: " + " ".join(notes)), fill=True)
        pdf.ln(3)

    for sec in report_data.get("sections", []):
        if pdf.get_y() > 245:
            pdf.add_page()
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", style="B", size=12)
        pdf.set_text_color(20, 21, 24)
        pdf.multi_cell(0, 6.5, _pdf_safe_text(f"{sec['number']}. {sec['title']}"))

        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", style="I", size=8.5)
        pdf.set_text_color(95, 99, 108)
        pdf.multi_cell(0, 4.5, _pdf_safe_text(f"Data Basis: {sec['classification']}"))

        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", size=9.5)
        pdf.set_text_color(32, 34, 38)
        pdf.multi_cell(0, 5.2, _pdf_safe_text(str(sec["summary"])))

        for item in sec.get("highlights", []):
            pdf.set_x(pdf.l_margin + 3)
            pdf.set_font("Helvetica", size=9)
            pdf.set_text_color(52, 55, 62)
            pdf.multi_cell(0, 4.8, _pdf_safe_text(f"- {item}"))
        pdf.ln(3)

    return bytes(pdf.output())
