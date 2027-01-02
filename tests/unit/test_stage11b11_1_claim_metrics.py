"""Stage 11B.11.1 unit tests for independent atomic factual claim & citation metrics."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.research_claim_evaluator import (  # noqa: E402
    AtomicClaimRecord,
    classify_citation_relevance,
    extract_atomic_claims,
    summarize_claim_metrics,
)


def test_clean_abstention_emits_not_applicable_zero_factual_claims() -> None:
    claims = extract_atomic_claims(
        response_text=(
            "**Local Extractive Summary (Deterministic, Not a Generative LLM)** — _no egress._\n\n"
            "**Insufficient repository evidence** to support the requested behavior."
        ),
        citations=[],
        question_id="Q1",
        repository_id="repo_a",
        repository_revision="abc123",
        system_configuration="B5.2",
        response_id="R1",
        should_abstain=True,
        expected_state="INSUFFICIENT_EVIDENCE",
    )
    assert len(claims) == 1
    assert claims[0].support_classification == "NOT_APPLICABLE"
    summary = summarize_claim_metrics(claims)
    assert summary["eligible_evaluated_claims"] == 0
    assert summary["primary"]["unsupported_rate"] is None


def test_valid_citation_does_not_entail_absent_premise_and_sensitivity_works() -> None:
    bounds = {"src/app.py": 50}
    claims = extract_atomic_claims(
        response_text=(
            "**Local Extractive Summary (Deterministic, Not a Generative LLM)** — _no egress._\n\n"
            "**Most Relevant Code Locations:**\n"
            "- `src/app.py` lines `1-20` [IMPLEMENTATION] (`create_app`)\n"
            "- **Verified in implementation:** `create_app`"
        ),
        citations=[{"file_path": "src/app.py", "start_line": 1, "end_line": 20}],
        question_id="Q2",
        repository_id="repo_a",
        repository_revision="abc123",
        system_configuration="B5.2",
        response_id="R2",
        file_line_bounds=bounds,
        should_abstain=True,
        expected_state="INSUFFICIENT_EVIDENCE",
    )
    by_cat = {c.claim_category: c for c in claims}
    # Valid path/lines MUST NOT auto-count as FULLY_SUPPORTED when premise is absent!
    assert by_cat["CODE_LOCATION"].support_classification == "UNVERIFIABLE"
    assert by_cat["CODE_LOCATION"].evaluation_method == "AGENT_ASSISTED"
    # General prose assertion remains NOT_EVALUATED without semantic reviewer
    assert by_cat["BEHAVIORAL_ASSERTION"].support_classification == "NOT_EVALUATED"

    mixed = [
        *claims,
        AtomicClaimRecord(
            claim_id="C_P",
            question_id="Q2",
            repository_id="repo_a",
            repository_revision="abc123",
            system_configuration="B5.2",
            response_id="R2",
            claim_text="Partial claim",
            claim_category="METADATA_FACT",
            support_classification="PARTIALLY_SUPPORTED",
            evaluation_method="DETERMINISTIC_CHECK",
        ),
    ]
    s = summarize_claim_metrics(mixed)
    assert s["eligible_evaluated_claims"] == 2
    assert s["not_evaluated_claims"] == 1
    assert s["sensitivity_analysis"]["strict_partial_as_unsupported_rate"] == 0.5
    assert s["sensitivity_analysis"]["primary_unsupported_only_rate"] == 0.0
    assert s["sensitivity_analysis"]["lenient_partial_as_supported_rate"] == 0.5


def test_out_of_bounds_or_missing_path_classified_distinctly() -> None:
    claims = extract_atomic_claims(
        response_text=(
            "**Most Relevant Code Locations:**\n"
            "- `src/missing.py` lines `1-10` [IMPLEMENTATION]\n"
            "- `src/real.py` lines `1-999` [IMPLEMENTATION]\n"
        ),
        citations=[{"file_path": "src/real.py", "start_line": 1, "end_line": 10}],
        question_id="Q3",
        repository_id="repo_b",
        repository_revision="def456",
        system_configuration="B5.2",
        response_id="R3",
        file_line_bounds={"src/real.py": 20},
    )
    assert claims[0].support_classification == "UNSUPPORTED"
    assert claims[1].support_classification == "CONTRADICTED"


def test_citation_relevance_categories() -> None:
    assert (
        classify_citation_relevance(
            citation={"file_path": "src/a.py"},
            expected_files=["src/a.py"],
            prompt_slice="single_file",
        )
        == "CORE_SUPPORTING"
    )
    assert (
        classify_citation_relevance(
            citation={"file_path": "src/b.py"},
            expected_files=["src/a.py"],
            prompt_slice="metadata",
        )
        == "SUPPORTING_CONTEXT"
    )
    assert (
        classify_citation_relevance(
            citation={"file_path": "src/c.py"},
            expected_files=["src/a.py"],
            prompt_slice="single_file",
        )
        == "TANGENTIAL"
    )

