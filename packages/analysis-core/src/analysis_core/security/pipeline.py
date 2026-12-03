"""Unified Phase 4 security scanning and technical debt orchestration."""

from __future__ import annotations

from pathlib import Path

from analysis_core.ingestion.indexer import IndexedFile
from analysis_core.security.custom_rules import run_custom_security_rules
from analysis_core.security.debt_analyzer import build_technical_debt_register
from analysis_core.security.models import SecurityAndDebtResult
from analysis_core.security.osv_adapter import OsvScannerAdapter
from analysis_core.security.semgrep_adapter import SemgrepScannerAdapter
from analysis_core.static_analysis.pipeline import StaticAnalysisResult


def run_security_and_debt_analysis(
    *,
    repo_root: Path,
    indexed_files: list[IndexedFile],
    static_result: StaticAnalysisResult,
    semgrep_adapter: SemgrepScannerAdapter | None = None,
    osv_adapter: OsvScannerAdapter | None = None,
) -> SecurityAndDebtResult:
    """Execute controlled security scanners and build prioritized technical debt register."""
    semgrep = semgrep_adapter or SemgrepScannerAdapter()
    osv = osv_adapter or OsvScannerAdapter()

    semgrep_findings, semgrep_cov = semgrep.scan(repo_root)
    osv_findings, vuln_pkgs, osv_cov = osv.scan(repo_root)
    custom_findings, custom_cov = run_custom_security_rules(
        repo_root=repo_root,
        indexed_files=indexed_files,
    )

    all_findings = semgrep_findings + osv_findings + custom_findings
    debt_items = build_technical_debt_register(
        findings=all_findings,
        static_result=static_result,
    )

    return SecurityAndDebtResult(
        findings=all_findings,
        coverage=[semgrep_cov, osv_cov, custom_cov],
        vulnerable_packages=vuln_pkgs,
        debt_items=debt_items,
    )
