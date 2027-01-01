"""Stage 11B.8 focused unit tests for evidence eligibility, abstention, and citation filtering."""

from __future__ import annotations

from ai_core.copilot_agent import CopilotAgentInput, _select_grounded_citations, run_copilot_agent
from ai_core.embeddings import (
    embed_text_deterministic,
    extract_query_profile,
    rank_chunks_hybrid,
)


def _chunk(
    path: str, start: int, end: int, snippet: str, sym: str | None = None
) -> dict[str, object]:
    return {
        "file_path": path,
        "start_line": start,
        "end_line": end,
        "symbol_name": sym,
        "snippet": snippet,
        "embedding": embed_text_deterministic(snippet),
    }


def test_repo_name_token_alone_never_satisfies_evidence_eligibility() -> None:
    chunks = [
        _chunk(
            "src/index.js",
            1,
            20,
            "export function clsx(...args) { return args.filter(Boolean).join(' '); }",
            "clsx",
        ),
        _chunk(
            "src/lite.js",
            1,
            10,
            "export function clsx(str) { return str || ''; }",
            "clsx",
        ),
        _chunk(
            "package.json",
            1,
            10,
            '{"name": "clsx", "version": "2.1.1"}',
            None,
        ),
    ]
    bounds = {"src/index.js": 20, "src/lite.js": 10, "package.json": 10}

    # Diagnostic U-CLSX-02 regression: repo name alone must abstain
    out = run_copilot_agent(
        CopilotAgentInput(
            question="Which GraphQL subscription resolver manages Redis pubsub channels in clsx?",
            project_name="public_clsx_mit",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert "Insufficient repository evidence" in out.content
    assert "Please clarify" in out.content
    assert out.citations == []
    assert out.provider == "LOCAL_EXTRACTIVE"
    assert out.egress_used is False


def test_ms_repo_name_and_generic_unit_token_abstain_on_unrelated_query() -> None:
    chunks = [
        _chunk("src/index.ts", 50, 62, "export function ms(value) { return value; }", "ms"),
        _chunk("src/index.ts", 190, 215, "function fmtLong(ms) { return `${ms} ms`; }", "fmtLong"),
    ]
    bounds = {"src/index.ts": 240}
    out = run_copilot_agent(
        CopilotAgentInput(
            question="Which PostgreSQL migration script creates the billing ledger tables in ms?",
            project_name="public_ms_mit",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert "Insufficient repository evidence" in out.content
    assert out.citations == []


def test_stemming_and_metadata_query_preserve_legitimate_answers() -> None:
    # P-CL-04 morphology: model <-> models.py, notes <-> SpecimenNote
    chunks = [
        _chunk(
            "src/models.py",
            24,
            29,
            "class SpecimenNote(Base):\n    patient_id = Column(Integer)\n    note_text = String()",
            "SpecimenNote",
        ),
        _chunk(
            "src/app.py",
            10,
            15,
            "def list_patients(): return {'model': 'patients'}",
            "list_patients",
        ),
        _chunk(
            "package.json",
            1,
            5,
            '{"name": "clinical-ledger", "dependencies": {"flask": "3.0"}}',
            None,
        ),
    ]
    bounds = {"src/models.py": 30, "src/app.py": 20, "package.json": 10}
    q = "Which model stores clinical notes and is its relationship enforced?"
    ranked = rank_chunks_hybrid(
        query=q,
        query_embedding=embed_text_deterministic(q),
        candidates=chunks,
        top_k=3,
        project_name="heldout_py_clinical_ledger",
    )
    assert ranked[0]["file_path"] == "src/models.py"
    assert ranked[0]["is_evidence_eligible"] is True

    out = run_copilot_agent(
        CopilotAgentInput(
            question=q,
            project_name="heldout_py_clinical_ledger",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert "Insufficient repository evidence" not in out.content
    assert out.citations[0].file_path == "src/models.py"

    # Metadata question about package manifest must still succeed
    prof = extract_query_profile("What dependencies are listed in package.json?", "public_clsx_mit")
    assert prof["is_metadata_query"] is True
    meta_out = run_copilot_agent(
        CopilotAgentInput(
            question="What dependencies are listed in package.json?",
            project_name="clinical-ledger",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert "Insufficient repository evidence" not in meta_out.content
    assert any(c.file_path == "package.json" for c in meta_out.citations)


def test_secondary_filter_dedup_and_multifile_preservation() -> None:
    candidates = [
        {
            "file_path": "src/a.py",
            "start_line": 1,
            "end_line": 20,
            "retrieval_score": 0.65,
            "is_evidence_eligible": True,
            "matched_substantive_tokens": ["dispatch", "quote"],
        },
        # Overlapping chunk in same file -> deduplicated
        {
            "file_path": "src/a.py",
            "start_line": 10,
            "end_line": 30,
            "retrieval_score": 0.60,
            "is_evidence_eligible": True,
            "matched_substantive_tokens": ["dispatch"],
        },
        # Distinct file contributing new token -> preserved even if score < 0.55 * 0.65
        {
            "file_path": "src/b.py",
            "start_line": 5,
            "end_line": 18,
            "retrieval_score": 0.30,
            "is_evidence_eligible": True,
            "matched_substantive_tokens": ["tariff"],
        },
        # Weak trailing chunk adding ZERO new evidence -> filtered out
        {
            "file_path": "src/c.py",
            "start_line": 1,
            "end_line": 10,
            "retrieval_score": 0.25,
            "is_evidence_eligible": True,
            "matched_substantive_tokens": ["quote"],
        },
    ]
    selected = _select_grounded_citations(candidates)
    assert [(c["file_path"], c["start_line"]) for c in selected] == [
        ("src/a.py", 1),
        ("src/b.py", 5),
    ]
