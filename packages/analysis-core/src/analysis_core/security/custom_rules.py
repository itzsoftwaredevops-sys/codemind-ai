"""Deterministic AST and pattern-based security rule engine with secret redaction."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from analysis_core.ingestion.indexer import IndexedFile
from analysis_core.security.models import (
    DetectionSource,
    FindingConfidence,
    FindingSeverity,
    NormalizedSecurityFinding,
    ScannerCoverageStatus,
    compute_finding_fingerprint,
)
from analysis_core.security.redaction import redact_sensitive_snippet

_SECRET_RULE_PATTERNS: list[tuple[str, str, FindingSeverity, re.Pattern[str]]] = [
    (
        "custom.secret.openai_key",
        "Potential hardcoded API key token",
        FindingSeverity.CRITICAL,
        re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    ),
    (
        "custom.secret.google_api_key",
        "Potential hardcoded Google API key",
        FindingSeverity.CRITICAL,
        re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    ),
    (
        "custom.secret.github_token",
        "Potential hardcoded GitHub token",
        FindingSeverity.CRITICAL,
        re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{16,}\b"),
    ),
    (
        "custom.secret.aws_access_key",
        "Potential hardcoded AWS Access Key ID",
        FindingSeverity.CRITICAL,
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    ),
    (
        "custom.secret.private_key_block",
        "Hardcoded private key material",
        FindingSeverity.CRITICAL,
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ),
    (
        "custom.secret.hardcoded_credential",
        "Potential hardcoded password or secret literal",
        FindingSeverity.HIGH,
        re.compile(
            r"""(?i)\b(password|passwd|secret_key|api_key|private_key|jwt_secret)\b\s*[:=]\s*["'](?!(?:change-me|placeholder|example|your-|dummy|test))([^"'\n]{8,})["']"""
        ),
    ),
]

_JS_TS_RULES: list[
    tuple[str, str, FindingSeverity, FindingConfidence, str, re.Pattern[str], str]
] = [
    (
        "custom.js.eval_usage",
        "Dynamic code execution via eval/Function",
        FindingSeverity.HIGH,
        FindingConfidence.HIGH,
        "INJECTION",
        re.compile(r"\b(?:eval|Function)\s*\("),
        "Avoid dynamic code evaluation on untrusted inputs; use structured parsing.",
    ),
    (
        "custom.js.xss_sink",
        "Potential DOM XSS sink (dangerouslySetInnerHTML / innerHTML)",
        FindingSeverity.MEDIUM,
        FindingConfidence.MEDIUM,
        "INJECTION",
        re.compile(r"(?:\bdangerouslySetInnerHTML\b|\.innerHTML\s*=)"),
        "Sanitize HTML via DOMPurify or render safe text nodes.",
    ),
    (
        "custom.js.tls_disabled",
        "TLS certificate verification disabled (rejectUnauthorized: false)",
        FindingSeverity.HIGH,
        FindingConfidence.HIGH,
        "INSECURE_CONFIG",
        re.compile(r"rejectUnauthorized\s*:\s*false"),
        "Keep TLS certificate verification enabled in production connections.",
    ),
]


def _make_finding(
    *,
    rule_id: str,
    title: str,
    severity: FindingSeverity,
    confidence: FindingConfidence,
    category: str,
    file_path: str,
    line_no: int,
    raw_line: str,
    explanation: str,
    remediation: str,
) -> NormalizedSecurityFinding:
    return NormalizedSecurityFinding(
        rule_id=rule_id,
        title=title,
        severity=severity,
        confidence=confidence,
        category=category,
        file_path=file_path,
        start_line=line_no,
        end_line=line_no,
        evidence_snippet_redacted=redact_sensitive_snippet(raw_line),
        detection_source=DetectionSource.CUSTOM_RULE,
        explanation=explanation,
        remediation=remediation,
        fingerprint=compute_finding_fingerprint(
            detection_source=DetectionSource.CUSTOM_RULE.value,
            rule_id=rule_id,
            file_path=file_path,
            start_line=line_no,
        ),
    )


def _scan_python_ast(
    file_path: str,
    source_text: str,
    lines: list[str],
) -> list[NormalizedSecurityFinding]:
    findings: list[NormalizedSecurityFinding] = []
    try:
        tree = ast.parse(source_text, filename=file_path)
    except SyntaxError:
        return findings

    def line_text(lineno: int) -> str:
        if 1 <= lineno <= len(lines):
            return lines[lineno - 1]
        return ""

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        lineno = getattr(node, "lineno", 1)
        func = node.func
        func_name = func.id if isinstance(func, ast.Name) else ""
        attr_name = func.attr if isinstance(func, ast.Attribute) else ""
        obj_name = (
            func.value.id
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
            else ""
        )

        if func_name in {"eval", "exec"}:
            findings.append(
                _make_finding(
                    rule_id=f"custom.py.{func_name}_call",
                    title=f"Dynamic code execution via {func_name}()",
                    severity=FindingSeverity.HIGH,
                    confidence=FindingConfidence.HIGH,
                    category="INJECTION",
                    file_path=file_path,
                    line_no=lineno,
                    raw_line=line_text(lineno),
                    explanation=(
                        f"Calling {func_name}() can execute arbitrary code if input reaches it."
                    ),
                    remediation=(
                        "Replace dynamic evaluation with safe data parsing or explicit dispatch."
                    ),
                )
            )
        elif obj_name == "subprocess" and attr_name in {"run", "Popen", "call", "check_output"}:
            for kw in node.keywords:
                if (
                    kw.arg == "shell"
                    and isinstance(kw.value, ast.Constant)
                    and kw.value.value is True
                ):
                    findings.append(
                        _make_finding(
                            rule_id="custom.py.subprocess_shell_true",
                            title="Subprocess invoked with shell=True",
                            severity=FindingSeverity.HIGH,
                            confidence=FindingConfidence.HIGH,
                            category="INJECTION",
                            file_path=file_path,
                            line_no=lineno,
                            raw_line=line_text(lineno),
                            explanation="Passing shell=True increases command injection risk.",
                            remediation="Pass an explicit argument list with shell=False.",
                        )
                    )
        elif obj_name == "os" and attr_name == "system":
            findings.append(
                _make_finding(
                    rule_id="custom.py.os_system",
                    title="Shell command execution via os.system()",
                    severity=FindingSeverity.HIGH,
                    confidence=FindingConfidence.HIGH,
                    category="INJECTION",
                    file_path=file_path,
                    line_no=lineno,
                    raw_line=line_text(lineno),
                    explanation="os.system() invokes the system shell directly.",
                    remediation="Use subprocess.run([...], shell=False) with validated arguments.",
                )
            )
        elif obj_name == "pickle" and attr_name in {"loads", "load"}:
            findings.append(
                _make_finding(
                    rule_id="custom.py.unsafe_pickle",
                    title="Unsafe deserialization via pickle",
                    severity=FindingSeverity.HIGH,
                    confidence=FindingConfidence.MEDIUM,
                    category="INSECURE_CONFIG",
                    file_path=file_path,
                    line_no=lineno,
                    raw_line=line_text(lineno),
                    explanation=(
                        "Deserializing untrusted pickle payloads allows arbitrary code execution."
                    ),
                    remediation="Use JSON or a schema-validated format for untrusted data.",
                )
            )
        elif obj_name == "yaml" and attr_name == "load":
            has_safe_loader = any(
                kw.arg == "Loader"
                and isinstance(kw.value, ast.Attribute | ast.Name)
                and "Safe" in (kw.value.id if isinstance(kw.value, ast.Name) else kw.value.attr)
                for kw in node.keywords
            )
            if not has_safe_loader:
                findings.append(
                    _make_finding(
                        rule_id="custom.py.unsafe_yaml_load",
                        title="yaml.load() without SafeLoader",
                        severity=FindingSeverity.HIGH,
                        confidence=FindingConfidence.MEDIUM,
                        category="INSECURE_CONFIG",
                        file_path=file_path,
                        line_no=lineno,
                        raw_line=line_text(lineno),
                        explanation=(
                            "yaml.load() with an unsafe loader can construct arbitrary objects."
                        ),
                        remediation="Use yaml.safe_load() or Loader=yaml.SafeLoader.",
                    )
                )
        elif obj_name == "hashlib" and attr_name in {"md5", "sha1"}:
            findings.append(
                _make_finding(
                    rule_id=f"custom.py.weak_hash_{attr_name}",
                    title=f"Weak cryptographic hash function ({attr_name})",
                    severity=FindingSeverity.LOW,
                    confidence=FindingConfidence.MEDIUM,
                    category="INSECURE_CONFIG",
                    file_path=file_path,
                    line_no=lineno,
                    raw_line=line_text(lineno),
                    explanation=(
                        f"{attr_name.upper()} is collision-vulnerable for security contexts."
                    ),
                    remediation="Use SHA-256+ for integrity or Argon2id/bcrypt for passwords.",
                )
            )
        elif attr_name in {"execute", "executemany"} and node.args:
            first_arg = node.args[0]
            if isinstance(first_arg, ast.JoinedStr) or (
                isinstance(first_arg, ast.BinOp) and isinstance(first_arg.op, (ast.Add, ast.Mod))
            ):
                findings.append(
                    _make_finding(
                        rule_id="custom.py.sql_string_interpolation",
                        title="Potential SQL injection via string-formatted query",
                        severity=FindingSeverity.HIGH,
                        confidence=FindingConfidence.MEDIUM,
                        category="INJECTION",
                        file_path=file_path,
                        line_no=lineno,
                        raw_line=line_text(lineno),
                        explanation=(
                            "Dynamic string formatting inside execute() may allow SQL injection."
                        ),
                        remediation="Use parameterized SQL bind placeholders.",
                    )
                )

    return findings


def run_custom_security_rules(
    *,
    repo_root: Path,
    indexed_files: list[IndexedFile],
) -> tuple[list[NormalizedSecurityFinding], ScannerCoverageStatus]:
    """Run deterministic secret detection and language-specific static security rules."""
    findings: list[NormalizedSecurityFinding] = []
    seen_fps: set[str] = set()
    scanned_count = 0

    for item in indexed_files:
        if item.is_ignored or item.is_binary or item.size_bytes > 512_000:
            continue
        if item.path.endswith(".env.example"):
            continue
        if item.language not in {
            "Python",
            "TypeScript",
            "JavaScript",
            "JSON",
            "YAML",
            "TOML",
        }:
            continue

        try:
            content = (repo_root / item.path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        scanned_count += 1
        lines = content.splitlines()

        for lineno, line in enumerate(lines, start=1):
            for rule_id, title, sev, pattern in _SECRET_RULE_PATTERNS:
                if pattern.search(line):
                    finding = _make_finding(
                        rule_id=rule_id,
                        title=title,
                        severity=sev,
                        confidence=FindingConfidence.HIGH,
                        category="HARDCODED_SECRET",
                        file_path=item.path,
                        line_no=lineno,
                        raw_line=line,
                        explanation=(
                            "Hardcoded credentials in source control risk unauthorized access."
                        ),
                        remediation=(
                            "Move secrets to environment variables or a secret manager "
                            "and rotate exposed keys."
                        ),
                    )
                    if finding.fingerprint not in seen_fps:
                        seen_fps.add(finding.fingerprint)
                        findings.append(finding)

            if item.language in {"JavaScript", "TypeScript"}:
                for rule_id, title, sev, conf, cat, pat, rem in _JS_TS_RULES:
                    if pat.search(line):
                        finding = _make_finding(
                            rule_id=rule_id,
                            title=title,
                            severity=sev,
                            confidence=conf,
                            category=cat,
                            file_path=item.path,
                            line_no=lineno,
                            raw_line=line,
                            explanation=f"Detected pattern matching {title.lower()}.",
                            remediation=rem,
                        )
                        if finding.fingerprint not in seen_fps:
                            seen_fps.add(finding.fingerprint)
                            findings.append(finding)

        if item.language == "Python":
            for finding in _scan_python_ast(item.path, content, lines):
                if finding.fingerprint not in seen_fps:
                    seen_fps.add(finding.fingerprint)
                    findings.append(finding)

    coverage = ScannerCoverageStatus(
        scanner="CUSTOM_RULE",
        available=True,
        status="EXECUTED",
        findings_count=len(findings),
        detail=f"Built-in AST & secret hygiene rules scanned {scanned_count} text/code file(s).",
    )
    return findings, coverage
