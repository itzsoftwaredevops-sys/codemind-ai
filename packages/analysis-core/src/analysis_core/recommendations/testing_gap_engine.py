"""Testing gap detector and framework-appropriate unit test scaffold generator."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from analysis_core.ingestion.indexer import IndexedFile
from analysis_core.intelligence.api_extractor import ApiEndpointRecord
from analysis_core.recommendations.models import TestRecommendationRecord
from analysis_core.security.models import NormalizedSecurityFinding
from analysis_core.static_analysis.pipeline import StaticAnalysisResult

_TEST_FILE_RE = re.compile(
    r"(^|/)(tests?|__tests__)/|(\.|_)(test|spec)\.(py|js|jsx|ts|tsx)$",
    re.IGNORECASE,
)


def _is_test_file(path: str) -> bool:
    return bool(_TEST_FILE_RE.search(path))


def _load_test_corpus(repo_root: Path, indexed_files: list[IndexedFile]) -> str:
    """Concatenate test file text cleanly without executing any target repository code."""
    snippets: list[str] = []
    for item in indexed_files:
        if item.is_binary or item.is_ignored:
            continue
        if not _is_test_file(item.path):
            continue
        if item.size_bytes > 250_000:
            continue
        try:
            text = (repo_root / item.path).read_text(encoding="utf-8", errors="replace")
            snippets.append(f"\n# FILE: {item.path}\n{text}")
        except OSError:
            continue
    return "\n".join(snippets)


def _symbol_or_module_referenced(test_corpus: str, file_path: str, symbol: str | None) -> bool:
    if not test_corpus:
        return False
    if symbol:
        bare = symbol.split(".")[-1]
        return bool(re.search(rf"\b{re.escape(bare)}\b", test_corpus))
    stem = PurePosixPath(file_path).stem
    if stem and stem not in {"index", "__init__", "main", "app", "routes", "models"}:
        return bool(re.search(rf"\b{re.escape(stem)}\b", test_corpus))
    return False


def _python_module_import(file_path: str) -> str:
    clean = file_path.removesuffix(".py").replace("/", ".")
    if clean.startswith("src."):
        clean = clean.removeprefix("src.")
    return clean.removesuffix(".__init__")


def _build_python_scaffold(
    *,
    file_path: str,
    symbol_name: str | None,
    cases: list[str],
) -> str:
    mod_path = _python_module_import(file_path)
    target = (symbol_name or "target_handler").split(".")[-1]
    case_comments = "\n".join(f"    # - {c}" for c in cases)
    return (
        f"import pytest\n"
        f"from {mod_path} import {target}\n\n\n"
        f"def test_{target}_behavior() -> None:\n"
        f"    # Suggested verification scenarios:\n"
        f"{case_comments}\n"
        f"    pytest.fail('Replace scaffold assertion with real inputs for {target}')\n"
    )


def _build_js_ts_scaffold(
    *,
    file_path: str,
    symbol_name: str | None,
    cases: list[str],
) -> str:
    target = (symbol_name or "handler").split(".")[-1]
    clean_import = "./" + re.sub(r"\.(ts|tsx|js|jsx)$", "", file_path)
    case_blocks = "\n\n".join(
        f"  it({c!r}, () => {{\n    expect({target}).toBeDefined();\n  }});" for c in cases[:3]
    )
    return (
        f"import {{ describe, expect, it }} from 'vitest';\n"
        f"// Adjust relative import path if needed:\n"
        f"// import {{ {target} }} from '{clean_import}';\n"
        f"const {target} = undefined;\n\n"
        f"describe('{target}', () => {{\n"
        f"{case_blocks}\n"
        f"}});\n"
    )


def generate_testing_recommendations(
    *,
    repo_root: Path,
    indexed_files: list[IndexedFile],
    static_result: StaticAnalysisResult,
    api_endpoints: list[ApiEndpointRecord],
    security_findings: list[NormalizedSecurityFinding],
) -> list[TestRecommendationRecord]:
    """Identify untested modules, endpoints, and complex/security-sensitive symbols."""
    test_corpus = _load_test_corpus(repo_root, indexed_files)
    endpoints_by_file: dict[str, list[ApiEndpointRecord]] = {}
    for ep in api_endpoints:
        endpoints_by_file.setdefault(ep.file_path, []).append(ep)

    findings_by_file: dict[str, list[NormalizedSecurityFinding]] = {}
    for f in security_findings:
        findings_by_file.setdefault(f.file_path, []).append(f)

    recs: list[TestRecommendationRecord] = []
    seen: set[tuple[str, str | None]] = set()

    # 1. Complex or critical functions not referenced in tests
    for parse_res in static_result.parse_results:
        if _is_test_file(parse_res.file_path):
            continue
        is_python = parse_res.language == "Python"
        file_findings = findings_by_file.get(parse_res.file_path, [])
        file_endpoints = endpoints_by_file.get(parse_res.file_path, [])

        for sym in parse_res.symbols:
            if sym.name.startswith("_") and sym.cyclomatic_complexity < 5:
                continue
            covered = _symbol_or_module_referenced(
                test_corpus, parse_res.file_path, sym.qualified_name
            )
            if covered:
                continue

            is_endpoint_handler = any(ep.handler_name == sym.name for ep in file_endpoints)
            high_risk = (
                sym.cyclomatic_complexity >= 4
                or is_endpoint_handler
                or bool(file_findings)
                or sym.line_count >= 25
            )
            if not high_risk:
                continue

            key = (parse_res.file_path, sym.qualified_name)
            if key in seen:
                continue
            seen.add(key)

            reasons: list[str] = ["No test reference detected in repository test files"]
            if is_endpoint_handler:
                reasons.append("implements an exposed API route")
            if sym.cyclomatic_complexity >= 4:
                reasons.append(f"cyclomatic complexity is {sym.cyclomatic_complexity}")
            if file_findings:
                reasons.append(f"resides in a file with {len(file_findings)} security finding(s)")

            cases = [
                f"Happy path returns expected output for `{sym.name}`",
                f"Boundary inputs to `{sym.name}` fail safely without unhandled exceptions",
            ]
            if is_endpoint_handler:
                cases.append("Unauthorized / cross-tenant callers receive 401/403 status")
            if sym.cyclomatic_complexity >= 6:
                cases.append(
                    f"Branch coverage exercises conditional paths (CC={sym.cyclomatic_complexity})"
                )

            scaffold = (
                _build_python_scaffold(
                    file_path=parse_res.file_path,
                    symbol_name=sym.qualified_name,
                    cases=cases,
                )
                if is_python
                else _build_js_ts_scaffold(
                    file_path=parse_res.file_path,
                    symbol_name=sym.qualified_name,
                    cases=cases,
                )
            )
            score = 60 + (15 if is_endpoint_handler else 0) + min(20, sym.cyclomatic_complexity * 2)
            recs.append(
                TestRecommendationRecord(
                    target_file=parse_res.file_path,
                    target_symbol=sym.qualified_name,
                    reason="; ".join(reasons) + ".",
                    suggested_cases=cases,
                    scaffold_code=scaffold,
                    priority_score=min(95, score),
                    is_ai_generated=False,
                )
            )

    # 2. Untested files defining API routes that had no symbol match
    for file_path, eps in endpoints_by_file.items():
        if _is_test_file(file_path):
            continue
        if any(r.target_file == file_path for r in recs):
            continue
        if _symbol_or_module_referenced(test_corpus, file_path, None):
            continue
        cases = [
            f"{ep.http_method} {ep.route_path} returns valid schema on authenticated request"
            for ep in eps[:3]
        ] + ["Verify authorization and malformed payload handling (400/401/403/422)"]
        is_python = file_path.endswith(".py")
        scaffold = (
            _build_python_scaffold(
                file_path=file_path,
                symbol_name=eps[0].handler_name,
                cases=cases,
            )
            if is_python
            else _build_js_ts_scaffold(
                file_path=file_path,
                symbol_name=eps[0].handler_name,
                cases=cases,
            )
        )
        recs.append(
            TestRecommendationRecord(
                target_file=file_path,
                target_symbol=eps[0].handler_name,
                reason=(
                    f"Exposes {len(eps)} API endpoint(s) without matching automated test coverage."
                ),
                suggested_cases=cases,
                scaffold_code=scaffold,
                priority_score=84,
                is_ai_generated=False,
            )
        )

    recs.sort(key=lambda r: r.priority_score, reverse=True)
    return recs[:40]
