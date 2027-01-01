"""Unit tests for Stage 11B.9 B4 Copilot reliability fixes (C1, C2, C3)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ai_core import (
    CopilotAgentInput,
    chunk_repository_files,
    embed_text_deterministic,
    run_copilot_agent,
)
from language_adapters import PythonAdapter


@dataclass
class _FakeFile:
    path: str
    language: str
    size_bytes: int
    line_count: int
    is_binary: bool = False
    is_ignored: bool = False


def _make_chunks(
    repo_root: Path, rel_path: str, language: str = "Python"
) -> list[dict[str, object]]:
    full = repo_root / rel_path
    src = full.read_text(encoding="utf-8")
    adapter = PythonAdapter()
    syms: dict[str, list[tuple[str, int, int]]] = {}
    if language == "Python":
        parsed = adapter.parse_file(rel_path, src)
        syms[rel_path] = [(s.qualified_name, s.start_line, s.end_line) for s in parsed.symbols]
    fitem = _FakeFile(
        path=rel_path,
        language=language,
        size_bytes=len(src.encode("utf-8")),
        line_count=len(src.splitlines()),
    )
    chunks = chunk_repository_files(
        repo_root=repo_root, indexed_files=[fitem], symbols_by_file=syms
    )
    return [
        {
            "file_path": c.file_path,
            "start_line": c.start_line,
            "end_line": c.end_line,
            "symbol_name": c.symbol_name,
            "snippet": c.chunk_text,
            "embedding": embed_text_deterministic(c.chunk_text),
        }
        for c in chunks
    ]


def test_c2_python_decorator_spans_and_module_preamble(tmp_path: Path) -> None:
    code = (
        '"""Module doc."""\n'
        "from flask import Blueprint, jsonify\n\n"
        "UNRELATED_CONSTANT = 42\n"
        'sensor_bp = Blueprint("sensor", __name__, url_prefix="/sensor")\n\n'
        "def ordinary_helper(x: int) -> int:\n"
        "    return x + 1\n\n"
        "@sensor_bp.get(\"/health\")\n"
        "@sensor_bp.route(\n"
        '    "/ping",\n'
        '    methods=["GET"],\n'
        ")\n"
        "async def sensor_health() -> tuple[object, int]:\n"
        '    return jsonify({"status": "ok"}), 200\n\n'
        "class Service:\n"
        "    @staticmethod\n"
        "    def format_value(v: int) -> str:\n"
        "        return str(v)\n"
    )
    (tmp_path / "web.py").write_text(code, encoding="utf-8")
    chunks = _make_chunks(tmp_path, "web.py", "Python")

    # Module preamble captures sensor_bp Blueprint definition
    assert any("sensor_bp = Blueprint" in str(c["snippet"]) for c in chunks)

    # Decorated async function preserves stacked + multiline decorators, excludes UNRELATED_CONSTANT
    health = next(c for c in chunks if c["symbol_name"] == "sensor_health")
    health_snip = str(health["snippet"])
    assert '@sensor_bp.get("/health")' in health_snip
    assert 'methods=["GET"]' in health_snip
    assert "UNRELATED_CONSTANT" not in health_snip
    assert int(health["start_line"]) == 10

    # Decorated class method preserves @staticmethod
    fmt = next(c for c in chunks if c["symbol_name"] == "Service.format_value")
    assert "@staticmethod" in str(fmt["snippet"])

    # Ordinary function does not pull in preceding unrelated statement
    helper = next(c for c in chunks if c["symbol_name"] == "ordinary_helper")
    assert "UNRELATED_CONSTANT" not in str(helper["snippet"])
    assert int(helper["start_line"]) == 7


def test_c1_entity_anchored_false_premise_abstains(tmp_path: Path) -> None:
    ts_code = (
        "export class EventsController {\n"
        "  getBrokerStatus(): { healthy: boolean } {\n"
        "    return { healthy: true };\n"
        "  }\n"
        "}\n"
    )
    (tmp_path / "events.controller.ts").write_text(ts_code, encoding="utf-8")
    chunks = _make_chunks(tmp_path, "events.controller.ts", "TypeScript")
    out = run_copilot_agent(
        CopilotAgentInput(
            question="How does Keycloak validate JWT scopes for EventsController?",
            project_name="event_broker",
            chunks=chunks,
            file_line_bounds={"events.controller.ts": 5},
            structural_context={"languages": ["TypeScript"]},
            allow_code_egress=False,
        )
    )
    assert out.provider == "LOCAL_EXTRACTIVE"
    assert out.egress_used is False
    assert out.evidence_state == "INSUFFICIENT_EVIDENCE"
    assert out.citations == []
    assert "EventsController" in out.content
    assert "Keycloak" in out.content


def test_c1_partial_evidence_flags_missing_term(tmp_path: Path) -> None:
    js_code = (
        "function summarizeLedger(entries) {\n"
        "  return entries.reduce((acc, row) => acc + row.amountCents, 0);\n"
        "}\n"
        "module.exports = { summarizeLedger };\n"
    )
    (tmp_path / "billing.js").write_text(js_code, encoding="utf-8")
    chunks = _make_chunks(tmp_path, "billing.js", "JavaScript")
    out = run_copilot_agent(
        CopilotAgentInput(
            question="How does summarizeLedger total invoice entries and PDF export rendering?",
            project_name="invoice_ledger",
            chunks=chunks,
            file_line_bounds={"billing.js": 4},
            structural_context={"languages": ["JavaScript"]},
            allow_code_egress=False,
        )
    )
    assert out.evidence_state == "PARTIAL_EVIDENCE"
    assert "PDF" in out.content
    assert len(out.citations) >= 1


def test_c3_metadata_listing_uses_authorized_scope_only() -> None:
    out = run_copilot_agent(
        CopilotAgentInput(
            question="List the files inside this repository structure.",
            project_name="text_sanitize",
            chunks=[],
            file_line_bounds={
                "package.json": 9,
                "src/cards.js": 8,
                "src/strings.js": 16,
                "src/server.ts": 5,
            },
            structural_context={"languages": ["JavaScript", "TypeScript"]},
            allow_code_egress=False,
        )
    )
    assert out.query_intent == "REPO_METADATA"
    assert out.evidence_state == "SUFFICIENT_EVIDENCE"
    assert out.provider == "LOCAL_EXTRACTIVE"
    assert out.egress_used is False
    assert "Metadata-Based Repository Summary" in out.content
    assert "src/cards.js" in out.content
    assert "src/server.ts" in out.content
    assert "JavaScript, TypeScript" in out.content
    allowed = {"package.json", "src/cards.js", "src/strings.js", "src/server.ts"}
    assert all(c.file_path in allowed for c in out.citations)
    assert all(1 <= c.start_line <= c.end_line for c in out.citations)
