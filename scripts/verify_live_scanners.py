"""Live verification script for Semgrep, OSV-Scanner, and Custom AST scanners."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = str(ROOT / "packages" / "analysis-core" / "src")
if SRC_PATH not in sys.path:
    sys.path.insert(0, SRC_PATH)

from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.security.custom_rules import run_custom_security_rules  # noqa: E402
from analysis_core.security.osv_adapter import OsvScannerAdapter  # noqa: E402
from analysis_core.security.semgrep_adapter import SemgrepScannerAdapter  # noqa: E402


def _binary_version(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, shell=False, capture_output=True, text=True, check=False)  # noqa: S603
    if proc.returncode != 0:
        return "ERROR"
    return (proc.stdout or proc.stderr or "").strip().splitlines()[0]


def main() -> int:
    semgrep_bin = shutil.which("semgrep")
    osv_bin = shutil.which("osv-scanner")
    if not semgrep_bin or not osv_bin:
        print(
            json.dumps(
                {
                    "error": "MISSING_SCANNER_BINARIES",
                    "semgrep": semgrep_bin,
                    "osv_scanner": osv_bin,
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 1

    tmp_dir = Path(tempfile.mkdtemp(prefix="codemind_scanner_verify_"))
    try:
        vuln_repo = tmp_dir / "vuln_repo"
        clean_repo = tmp_dir / "clean_repo"
        rules_file = tmp_dir / "semgrep_verify.yml"
        vuln_repo.mkdir()
        clean_repo.mkdir()

        rules_file.write_text(
            "\n".join(
                [
                    "rules:",
                    "  - id: verify.python.subprocess-shell-true",
                    "    pattern: subprocess.run(..., shell=True, ...)",
                    '    message: "Subprocess invoked with shell=True"',
                    "    languages: [python]",
                    "    severity: ERROR",
                ]
            )
            + "\n",
            encoding="utf-8",
        )

        # Positive control repo: vulnerable shell=True, secret, and requests==2.19.0
        vuln_py = vuln_repo / "app.py"
        vuln_py.write_text(
            'import subprocess\n'
            'OPENAI_API_KEY = "sk-live-secret-verification-token-123456"\n'
            'def run_cmd(arg: str) -> None:\n'
            '    subprocess.run(arg, shell=True, check=False)\n',
            encoding="utf-8",
        )
        (vuln_repo / "requirements.txt").write_text("requests==2.19.0\n", encoding="utf-8")

        # Clean negative control repo
        clean_py = clean_repo / "safe.py"
        clean_py.write_text(
            'import subprocess\n'
            'def run_safe() -> None:\n'
            '    subprocess.run(["echo", "ok"], shell=False, check=False)\n',
            encoding="utf-8",
        )
        (clean_repo / "requirements.txt").write_text(
            "typing-extensions==4.12.2\n", encoding="utf-8"
        )

        semgrep_pos, semgrep_pos_cov = SemgrepScannerAdapter(
            binary_path=semgrep_bin, config=str(rules_file)
        ).scan(vuln_repo)
        semgrep_neg, semgrep_neg_cov = SemgrepScannerAdapter(
            binary_path=semgrep_bin, config=str(rules_file)
        ).scan(clean_repo)

        osv_pos, osv_pkgs, osv_pos_cov = OsvScannerAdapter(binary_path=osv_bin).scan(vuln_repo)
        osv_clean, _, osv_clean_cov = OsvScannerAdapter(binary_path=osv_bin).scan(clean_repo)

        vuln_idx = index_repository(vuln_repo)
        clean_idx = index_repository(clean_repo)
        custom_pos, custom_pos_cov = run_custom_security_rules(
            repo_root=vuln_repo, indexed_files=vuln_idx.files
        )
        custom_neg, custom_neg_cov = run_custom_security_rules(
            repo_root=clean_repo, indexed_files=clean_idx.files
        )

        # Missing binary handling verification (must NEVER return clean/EXECUTED)
        unavail_semgrep_adapter = SemgrepScannerAdapter(binary_path=None, runner=None)
        unavail_semgrep_adapter._binary_path = None
        _, unavail_semgrep_cov = unavail_semgrep_adapter.scan(clean_repo)

        unavail_osv_adapter = OsvScannerAdapter(binary_path=None, runner=None)
        unavail_osv_adapter._binary_path = None
        _, _, unavail_osv_cov = unavail_osv_adapter.scan(clean_repo)

        report = {
            "semgrep_version": _binary_version([semgrep_bin, "--version"]),
            "osv_scanner_version": _binary_version([osv_bin, "--version"]),
            "semgrep_pos_coverage": semgrep_pos_cov.status,
            "semgrep_pos_detail": semgrep_pos_cov.detail,
            "semgrep_positive_findings": len(semgrep_pos),
            "semgrep_negative_findings": len(semgrep_neg),
            "osv_pos_coverage": osv_pos_cov.status,
            "osv_pos_detail": osv_pos_cov.detail,
            "osv_positive_findings": len(osv_pos),
            "osv_vulnerable_packages": sorted(osv_pkgs),
            "osv_clean_coverage": osv_clean_cov.status,
            "custom_rule_positive_findings": len(custom_pos),
            "custom_rule_negative_findings": len(custom_neg),
            "missing_binary_semgrep_status": unavail_semgrep_cov.status,
            "missing_binary_osv_status": unavail_osv_cov.status,
        }
        print(json.dumps(report, indent=2), flush=True)

        assert semgrep_pos_cov.status == "EXECUTED" and len(semgrep_pos) >= 1
        assert semgrep_neg_cov.status == "EXECUTED" and len(semgrep_neg) == 0
        assert osv_pos_cov.status == "EXECUTED" and "requests" in osv_pkgs and len(osv_pos) >= 1
        assert osv_clean_cov.status == "EXECUTED" and len(osv_clean) == 0
        assert custom_pos_cov.status == "EXECUTED" and len(custom_pos) >= 2
        assert custom_neg_cov.status == "EXECUTED" and len(custom_neg) == 0
        assert all("123456" not in f.evidence_snippet_redacted for f in custom_pos)
        assert unavail_semgrep_cov.status == "TOOL_UNAVAILABLE"
        assert unavail_osv_cov.status == "TOOL_UNAVAILABLE"
        return 0
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
