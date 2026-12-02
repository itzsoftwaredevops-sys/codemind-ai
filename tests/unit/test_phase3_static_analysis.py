"""Unit tests for Phase 3 language adapters, dependency graphs, metrics, and fixtures."""

from __future__ import annotations

from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.static_analysis.pipeline import run_static_analysis
from language_adapters import JsTsAdapter, PythonAdapter, SymbolKind

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_python_adapter_extracts_symbols_complexity_and_handles_syntax_errors() -> None:
    adapter = PythonAdapter()
    assert adapter.supports("src/service.py") is True
    assert adapter.supports("src/app.ts") is False

    billing_src = (
        FIXTURES_DIR / "python_sample" / "src" / "app" / "services" / "billing.py"
    ).read_text(encoding="utf-8")
    parsed = adapter.parse_file("src/app/services/billing.py", billing_src)
    assert parsed.parser_backend == "python-ast"
    assert len(parsed.imports) == 1
    assert parsed.imports[0].source_module == "app.models.invoice"
    assert len(parsed.symbols) == 1
    fn = parsed.symbols[0]
    assert fn.name == "calculate_invoice_total"
    assert fn.kind == SymbolKind.FUNCTION
    assert fn.cyclomatic_complexity >= 7
    assert fn.max_nesting >= 3

    # Syntax errors fall back gracefully to Tree-sitter without crashing
    broken = adapter.parse_file("broken.py", "import os\ndef broken(:\n    pass\n")
    assert broken.parser_backend == "tree-sitter-python-fallback"
    assert len(broken.parse_errors) == 1
    assert any(imp.source_module == "os" for imp in broken.imports)


def test_js_ts_adapter_extracts_tsx_ts_js_symbols_and_imports() -> None:
    adapter = JsTsAdapter()
    assert adapter.supports("src/app/page.tsx") is True
    assert adapter.supports("src/main.py") is False

    calc_src = (FIXTURES_DIR / "ts_js_sample" / "src" / "lib" / "calc.ts").read_text(
        encoding="utf-8"
    )
    ts_res = adapter.parse_file("src/lib/calc.ts", calc_src)
    assert ts_res.language == "TypeScript"
    assert ts_res.symbols[0].name == "computeScore"
    assert ts_res.symbols[0].cyclomatic_complexity >= 5

    js_src = (FIXTURES_DIR / "ts_js_sample" / "src" / "legacy" / "helper.js").read_text(
        encoding="utf-8"
    )
    js_res = adapter.parse_file("src/legacy/helper.js", js_src)
    assert js_res.language == "JavaScript"
    assert any(imp.source_module == "../lib/calc" for imp in js_res.imports)
    assert any(sym.qualified_name == "LegacyRunner.run" for sym in js_res.symbols)

    # Malformed TS syntax is reported gracefully
    bad_ts = adapter.parse_file("bad.ts", "export function broken( { return ;")
    assert len(bad_ts.parse_errors) >= 1


def test_static_analysis_pipeline_on_python_fixture() -> None:
    repo_root = FIXTURES_DIR / "python_sample"
    indexed = index_repository(repo_root)
    result = run_static_analysis(repo_root=repo_root, indexed_files=indexed.files)

    assert result.parsed_file_count == 4
    edges = {(e.source_file, e.target_file) for e in result.dependency_analysis.internal_edges}
    assert ("src/app/main.py", "src/app/routers/orders.py") in edges
    assert ("src/app/routers/orders.py", "src/app/services/billing.py") in edges
    assert ("src/app/services/billing.py", "src/app/models/invoice.py") in edges
    assert ("src/app/models/invoice.py", "src/app/services/billing.py") in edges

    # NetworkX detects billing <-> invoice cycle
    cycles = result.dependency_analysis.circular_dependencies
    assert any(
        "src/app/services/billing.py" in cyc and "src/app/models/invoice.py" in cyc
        for cyc in cycles
    )

    declared = {d.name: d for d in result.dependency_analysis.declared_dependencies}
    assert declared["fastapi"].is_unused_candidate is False
    assert declared["httpx"].is_unused_candidate is True

    nodes_by_file = {n.file_path: n for n in result.architecture_nodes}
    assert nodes_by_file["src/app/routers/orders.py"].node_type == "ROUTE"
    assert nodes_by_file["src/app/services/billing.py"].node_type == "SERVICE"
    assert nodes_by_file["src/app/models/invoice.py"].node_type == "MODEL"

    scopes = {r.scope: r.metric_kind for r in result.quality_analysis.records}
    assert scopes["REPO"] == "HEURISTIC"
    assert scopes["FILE"] == "MEASURED"
    assert scopes["FUNCTION"] == "MEASURED"


def test_static_analysis_pipeline_on_ts_js_fixture() -> None:
    repo_root = FIXTURES_DIR / "ts_js_sample"
    indexed = index_repository(repo_root)
    result = run_static_analysis(repo_root=repo_root, indexed_files=indexed.files)

    assert result.parsed_file_count == 4
    edges = {(e.source_file, e.target_file) for e in result.dependency_analysis.internal_edges}
    assert ("src/app/page.tsx", "src/components/Header.tsx") in edges
    assert ("src/app/page.tsx", "src/lib/calc.ts") in edges
    assert ("src/legacy/helper.js", "src/lib/calc.ts") in edges

    declared = {d.name: d for d in result.dependency_analysis.declared_dependencies}
    assert declared["react"].is_unused_candidate is False
    assert declared["lodash"].is_unused_candidate is True
