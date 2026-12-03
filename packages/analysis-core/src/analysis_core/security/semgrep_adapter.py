"""Controlled subprocess adapter for Semgrep static security scanning."""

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
from analysis_core.security.redaction import redact_sensitive_snippet

SubprocessRunner = Callable[..., subprocess.CompletedProcess[str]]

_SEVERITY_MAP: dict[str, FindingSeverity] = {
    "ERROR": FindingSeverity.HIGH,
    "WARNING": FindingSeverity.MEDIUM,
    "INFO": FindingSeverity.INFORMATIONAL,
    "CRITICAL": FindingSeverity.CRITICAL,
    "HIGH": FindingSeverity.HIGH,
    "MEDIUM": FindingSeverity.MEDIUM,
    "LOW": FindingSeverity.LOW,
}

_CONFIDENCE_MAP: dict[str, FindingConfidence] = {
    "HIGH": FindingConfidence.HIGH,
    "MEDIUM": FindingConfidence.MEDIUM,
    "LOW": FindingConfidence.LOW,
}


def parse_semgrep_json(raw_json: str, repo_root: Path) -> list[NormalizedSecurityFinding]:
    """Normalize Semgrep JSON output into CODEMIND AI finding records."""
    try:
        payload = json.loads(raw_json)
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, dict):
        return []

    results = payload.get("results", [])
    if not isinstance(results, list):
        return []

    findings: list[NormalizedSecurityFinding] = []
    root_resolved = repo_root.resolve()
    for item in results:
        if not isinstance(item, dict):
            continue
        raw_path = str(item.get("path", ""))
        rel_path = raw_path
        try:
            candidate = Path(raw_path).resolve()
            if candidate.is_relative_to(root_resolved):
                rel_path = candidate.relative_to(root_resolved).as_posix()
        except OSError:
            rel_path = raw_path.replace("\\", "/")

        extra = item.get("extra", {}) if isinstance(item.get("extra"), dict) else {}
        metadata = extra.get("metadata", {}) if isinstance(extra.get("metadata"), dict) else {}
        start_line = int((item.get("start") or {}).get("line", 1))
        end_line = int((item.get("end") or {}).get("line", start_line))
        rule_id = str(item.get("check_id", "semgrep.rule"))
        raw_sev = str(extra.get("severity", "WARNING")).upper()
        severity = _SEVERITY_MAP.get(raw_sev, FindingSeverity.MEDIUM)
        raw_conf = str(metadata.get("confidence", "MEDIUM")).upper()
        confidence = _CONFIDENCE_MAP.get(raw_conf, FindingConfidence.MEDIUM)
        category = str(metadata.get("category", "SAST")).upper()
        message = str(extra.get("message", rule_id))
        snippet = redact_sensitive_snippet(str(extra.get("lines", "")))
        remediation = str(
            metadata.get(
                "fix",
                "Review the flagged code path and apply input validation or safe API alternatives.",
            )
        )

        findings.append(
            NormalizedSecurityFinding(
                rule_id=rule_id,
                title=rule_id.split(".")[-1].replace("-", " ").title(),
                severity=severity,
                confidence=confidence,
                category=category,
                file_path=rel_path.replace("\\", "/"),
                start_line=max(start_line, 1),
                end_line=max(end_line, max(start_line, 1)),
                evidence_snippet_redacted=snippet,
                detection_source=DetectionSource.SEMGREP,
                explanation=message,
                remediation=remediation,
                fingerprint=compute_finding_fingerprint(
                    detection_source=DetectionSource.SEMGREP.value,
                    rule_id=rule_id,
                    file_path=rel_path.replace("\\", "/"),
                    start_line=max(start_line, 1),
                ),
            )
        )
    return findings


class SemgrepScannerAdapter:
    """Executes Semgrep in a controlled, shell-free subprocess when installed."""

    def __init__(
        self,
        *,
        binary_path: str | None = None,
        timeout_seconds: int = 180,
        config: str = "auto",
        runner: SubprocessRunner | None = None,
    ) -> None:
        self._binary_path = binary_path or shutil.which("semgrep")
        self._timeout_seconds = timeout_seconds
        self._config = config
        self._runner = runner or subprocess.run

    def scan(
        self, repo_root: Path
    ) -> tuple[list[NormalizedSecurityFinding], ScannerCoverageStatus]:
        if not self._binary_path:
            return [], ScannerCoverageStatus(
                scanner="SEMGREP",
                available=False,
                status="TOOL_UNAVAILABLE",
                findings_count=0,
                detail="semgrep binary is not installed in the worker environment.",
            )

        cmd = [
            self._binary_path,
            "scan",
            "--json",
            "--config",
            self._config,
            "--no-git-ignore",
            "--quiet",
            str(repo_root),
        ]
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
            return [], ScannerCoverageStatus(
                scanner="SEMGREP",
                available=False,
                status="ERROR",
                findings_count=0,
                detail=f"Semgrep execution failed: {exc}",
            )

        # Semgrep returns 0 (no findings / success) or 1 (findings found in some configs)
        if proc.returncode not in {0, 1}:
            raw_err = proc.stderr or proc.stdout or f"exit code {proc.returncode}"
            err_detail = raw_err.strip()[:300]
            return [], ScannerCoverageStatus(
                scanner="SEMGREP",
                available=False,
                status="TOOL_UNAVAILABLE" if "wsl" in err_detail.lower() else "ERROR",
                findings_count=0,
                detail=err_detail,
            )

        findings = parse_semgrep_json(proc.stdout or "", repo_root)
        return findings, ScannerCoverageStatus(
            scanner="SEMGREP",
            available=True,
            status="EXECUTED",
            findings_count=len(findings),
            detail=f"Semgrep completed with {len(findings)} normalized finding(s).",
        )
