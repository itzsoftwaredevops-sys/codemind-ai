"""Phase 8 engineering assessment reports and cross-commit snapshot diff engines."""

from analysis_core.reporting.assessment_report import (
    build_assessment_report_data,
    render_assessment_markdown,
    render_assessment_pdf_bytes,
)
from analysis_core.reporting.commit_diff import compare_analysis_snapshots

__all__ = [
    "build_assessment_report_data",
    "compare_analysis_snapshots",
    "render_assessment_markdown",
    "render_assessment_pdf_bytes",
]
