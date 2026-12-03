"""Unit tests for Phase 4 Semgrep/OSV subprocess adapters, secret redaction, and debt."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.security.models import DetectionSource, FindingSeverity
from analysis_core.security.osv_adapter import OsvScannerAdapter
from analysis_core.security.pipeline import run_security_and_debt_analysis
from analysis_core.security.redaction import redact_sensitive_snippet
from analysis_core.security.semgrep_adapter import SemgrepScannerAdapter
from analysis_core.static_analysis.pipeline import run_static_analysis


def test_secret_redaction_masks_tokens_and_passwords() -> None:
    raw = 'OPENAI_KEY = "sk-proj-1234567890abcdefSECRET"'
    redacted = redact_sensitive_snippet(raw)
    assert "1234567890abcdefSECRET" not in redacted
    assert "****" in redacted

    raw_pwd = 'db_password = "SuperSecretPassword99!"'
    redacted_pwd = redact_sensitive_snippet(raw_pwd)
    assert "SuperSecretPassword99!" not in redacted_pwd


def test_semgrep_adapter_controlled_subprocess_and_unavailable_handling(tmp_path: Path) -> None:
    # 1. Missing binary returns TOOL_UNAVAILABLE and zero fabricated findings
    missing = SemgrepScannerAdapter(binary_path="")
    missing._binary_path = None
    findings_none, cov_none = missing.scan(tmp_path)
    assert findings_none == []
    assert cov_none.available is False
    assert cov_none.status == "TOOL_UNAVAILABLE"

    # 2. Controlled subprocess execution parses real Semgrep JSON and enforces shell=False
    observed_kwargs: dict[str, object] = {}
    sample_json = json.dumps(
        {
            "results": [
                {
                    "check_id": "python.lang.security.audit.eval-detected",
                    "path": str(tmp_path / "app.py"),
                    "start": {"line": 4},
                    "end": {"line": 4},
                    "extra": {
                        "severity": "ERROR",
                        "message": "Detected eval() with dynamic argument.",
                        "lines": "eval(user_input)",
                        "metadata": {"confidence": "HIGH", "category": "security"},
                    },
                }
            ]
        }
    )

    def fake_runner(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        observed_kwargs.update(kwargs)
        assert isinstance(cmd, list)
        return subprocess.CompletedProcess(args=cmd, returncode=1, stdout=sample_json, stderr="")

    adapter = SemgrepScannerAdapter(binary_path="/usr/bin/semgrep", runner=fake_runner)
    findings, cov = adapter.scan(tmp_path)
    assert observed_kwargs.get("shell") is False
    assert cov.available is True
    assert cov.status == "EXECUTED"
    assert len(findings) == 1
    assert findings[0].detection_source == DetectionSource.SEMGREP
    assert findings[0].severity == FindingSeverity.HIGH
    assert findings[0].file_path == "app.py"
    assert findings[0].start_line == 4


def test_osv_adapter_controlled_subprocess_and_unavailable_handling(tmp_path: Path) -> None:
    missing = OsvScannerAdapter(binary_path="")
    missing._binary_path = None
    findings_none, pkgs_none, cov_none = missing.scan(tmp_path)
    assert findings_none == []
    assert pkgs_none == set()
    assert cov_none.status == "TOOL_UNAVAILABLE"

    osv_json = json.dumps(
        {
            "results": [
                {
                    "source": {"path": str(tmp_path / "requirements.txt")},
                    "packages": [
                        {
                            "package": {
                                "name": "urllib3",
                                "version": "1.26.0",
                                "ecosystem": "PyPI",
                            },
                            "vulnerabilities": [
                                {
                                    "id": "GHSA-34jh-p97f-mpxf",
                                    "summary": "urllib3 cookie leak vulnerability",
                                    "database_specific": {"severity": "HIGH"},
                                }
                            ],
                        }
                    ],
                }
            ]
        }
    )

    def fake_runner(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        assert kwargs.get("shell") is False
        return subprocess.CompletedProcess(args=cmd, returncode=1, stdout=osv_json, stderr="")

    adapter = OsvScannerAdapter(binary_path="/usr/bin/osv-scanner", runner=fake_runner)
    findings, vuln_pkgs, cov = adapter.scan(tmp_path)
    assert cov.status == "EXECUTED"
    assert "urllib3" in vuln_pkgs
    assert len(findings) == 1
    assert findings[0].detection_source == DetectionSource.OSV_SCANNER
    assert findings[0].category == "VULNERABLE_DEPENDENCY"


def test_custom_security_rules_and_technical_debt_register(tmp_path: Path) -> None:
    repo = tmp_path / "vuln_repo"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        '[project]\nname = "vuln"\ndependencies = ["requests>=2.0"]\n',
        encoding="utf-8",
    )
    (repo / "bad.py").write_text(
        (
            'import subprocess\n'
            'API_TOKEN = "sk-live-secret9876543210XYZ"\n'
            'def run_cmd(arg: str) -> None:\n'
            '    subprocess.run(arg, shell=True)\n'
            '    eval(arg)\n'
        ),
        encoding="utf-8",
    )
    (repo / "client.ts").write_text(
        'export const opts = { rejectUnauthorized: false };\n',
        encoding="utf-8",
    )

    indexed = index_repository(repo)
    static_res = run_static_analysis(repo_root=repo, indexed_files=indexed.files)
    sec_res = run_security_and_debt_analysis(
        repo_root=repo,
        indexed_files=indexed.files,
        static_result=static_res,
    )

    rule_ids = {f.rule_id for f in sec_res.findings}
    assert "custom.secret.openai_key" in rule_ids
    assert "custom.py.subprocess_shell_true" in rule_ids
    assert "custom.py.eval_call" in rule_ids
    assert "custom.js.tls_disabled" in rule_ids

    # Ensure raw secret value is never exposed in findings
    for finding in sec_res.findings:
        assert "secret9876543210XYZ" not in finding.evidence_snippet_redacted
        assert finding.detection_source == DetectionSource.CUSTOM_RULE

    # Technical debt items exist and explicitly mark effort as estimates
    assert len(sec_res.debt_items) >= 4
    assert all(item.is_estimate is True for item in sec_res.debt_items)
    assert all(
        item.estimated_effort_min_hrs <= item.estimated_effort_max_hrs
        for item in sec_res.debt_items
    )
