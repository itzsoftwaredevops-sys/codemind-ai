"""Controlled subprocess adapter for OSV-Scanner dependency vulnerability scanning."""

from __future__ import annotations

import json
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from analysis_core.security.models import (
    DetectionSource,
    FindingConfidence,
    FindingSeverity,
    NormalizedSecurityFinding,
    ScannerCoverageStatus,
    compute_finding_fingerprint,
)

SubprocessRunner = Callable[..., subprocess.CompletedProcess[str]]


def _map_osv_severity(vuln: dict[str, object]) -> FindingSeverity:
    db_specific = vuln.get("database_specific")
    if isinstance(db_specific, dict):
        raw_sev = str(db_specific.get("severity", "")).upper()
        if raw_sev in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}:
            return FindingSeverity(raw_sev)
    return FindingSeverity.HIGH


def parse_osv_json(
    raw_json: str,
    repo_root: Path,
) -> tuple[list[NormalizedSecurityFinding], set[str]]:
    """Normalize OSV-Scanner JSON output into CODEMIND AI vulnerability findings."""
    try:
        payload = json.loads(raw_json)
    except json.JSONDecodeError:
        return [], set()
    if not isinstance(payload, dict):
        return [], set()

    results = payload.get("results", [])
    if not isinstance(results, list):
        return [], set()

    findings: list[NormalizedSecurityFinding] = []
    vulnerable_pkgs: set[str] = set()
    root_resolved = repo_root.resolve()

    for res in results:
        if not isinstance(res, dict):
            continue
        source_obj = res.get("source", {})
        raw_path = (
            str(source_obj.get("path", "lockfile"))
            if isinstance(source_obj, dict)
            else "lockfile"
        )
        rel_path = raw_path
        try:
            cand = Path(raw_path).resolve()
            if cand.is_relative_to(root_resolved):
                rel_path = cand.relative_to(root_resolved).as_posix()
        except OSError:
            rel_path = raw_path.replace("\\", "/")

        packages = res.get("packages", [])
        if not isinstance(packages, list):
            continue

        for pkg_entry in packages:
            if not isinstance(pkg_entry, dict):
                continue
            pkg_info = pkg_entry.get("package", {})
            if not isinstance(pkg_info, dict):
                continue
            pkg_name = str(pkg_info.get("name", "unknown"))
            pkg_version = str(pkg_info.get("version", ""))
            ecosystem = str(pkg_info.get("ecosystem", ""))
            vulns = pkg_entry.get("vulnerabilities", [])
            if not isinstance(vulns, list):
                continue

            for vuln in vulns:
                if not isinstance(vuln, dict):
                    continue
                vuln_id = str(vuln.get("id", "OSV-UNKNOWN"))
                summary = str(vuln.get("summary", f"Known vulnerability {vuln_id} in {pkg_name}"))
                severity = _map_osv_severity(vuln)
                vulnerable_pkgs.add(pkg_name.lower())

                findings.append(
                    NormalizedSecurityFinding(
                        rule_id=vuln_id,
                        title=f"Vulnerable dependency: {pkg_name} ({vuln_id})",
                        severity=severity,
                        confidence=FindingConfidence.HIGH,
                        category="VULNERABLE_DEPENDENCY",
                        file_path=rel_path.replace("\\", "/"),
                        start_line=1,
                        end_line=1,
                        evidence_snippet_redacted=(
                            f"{ecosystem} package {pkg_name}@{pkg_version} matched {vuln_id}"
                        ),
                        detection_source=DetectionSource.OSV_SCANNER,
                        explanation=summary,
                        remediation=f"Upgrade {pkg_name} to a patched release resolving {vuln_id}.",
                        fingerprint=compute_finding_fingerprint(
                            detection_source=DetectionSource.OSV_SCANNER.value,
                            rule_id=f"{vuln_id}:{pkg_name}",
                            file_path=rel_path.replace("\\", "/"),
                            start_line=1,
                        ),
                        vulnerable_package=pkg_name,
                    )
                )

    return findings, vulnerable_pkgs


class OsvScannerAdapter:
    """Executes OSV-Scanner in a controlled, shell-free subprocess when installed."""

    def __init__(
        self,
        *,
        binary_path: str | None = None,
        timeout_seconds: int = 180,
        runner: SubprocessRunner | None = None,
    ) -> None:
        self._binary_path = binary_path or shutil.which("osv-scanner")
        self._timeout_seconds = timeout_seconds
        self._runner = runner or subprocess.run

    def scan(
        self, repo_root: Path
    ) -> tuple[list[NormalizedSecurityFinding], set[str], ScannerCoverageStatus]:
        if not self._binary_path:
            return [], set(), ScannerCoverageStatus(
                scanner="OSV_SCANNER",
                available=False,
                status="TOOL_UNAVAILABLE",
                findings_count=0,
                detail="osv-scanner binary is not installed in the worker environment.",
            )

        cmd = [self._binary_path, "scan", "--format", "json", "-r", str(repo_root)]
        try:
            proc = self._runner(
                cmd,
                shell=False,
                capture_output=True,
                text=True,
                timeout=self._timeout_seconds,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return [], set(), ScannerCoverageStatus(
                scanner="OSV_SCANNER",
                available=False,
                status="ERROR",
                findings_count=0,
                detail=f"OSV-Scanner execution failed: {exc}",
            )

        # osv-scanner returns 0 (clean) or 1 (vulnerabilities found)
        if proc.returncode not in {0, 1}:
            raw_err = proc.stderr or proc.stdout or f"exit code {proc.returncode}"
            err_detail = raw_err.strip()[:300]
            return [], set(), ScannerCoverageStatus(
                scanner="OSV_SCANNER",
                available=False,
                status="ERROR",
                findings_count=0,
                detail=err_detail,
            )

        findings, vuln_pkgs = parse_osv_json(proc.stdout or "", repo_root)
        return findings, vuln_pkgs, ScannerCoverageStatus(
            scanner="OSV_SCANNER",
            available=True,
            status="EXECUTED",
            findings_count=len(findings),
            detail=f"OSV-Scanner completed with {len(findings)} vulnerability finding(s).",
        )
