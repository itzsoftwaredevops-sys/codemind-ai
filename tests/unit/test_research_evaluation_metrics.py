"""Unit tests for Stage 11B.5/11B.6 research evaluation metric functions."""

from __future__ import annotations

from scripts.run_research_evaluation import (
    compute_citation_precision,
    compute_prf1_strict,
    compute_unsupported_claim_rate,
)


def test_prf1_strict_normal_and_undefined_denominators() -> None:
    res = compute_prf1_strict({("a", "b"), ("b", "c")}, {("a", "b"), ("c", "d")})
    assert res["tp"] == 1 and res["fp"] == 1 and res["fn"] == 1
    assert res["precision"] == 0.5 and res["recall"] == 0.5 and res["f1"] == 0.5
    assert res["precision_undefined"] is False
    assert res["recall_undefined"] is False
    assert res["f1_undefined"] is False

    empty = compute_prf1_strict(set(), set())
    assert empty["precision"] is None and empty["precision_undefined"] is True
    assert empty["recall"] is None and empty["recall_undefined"] is True
    assert empty["f1"] is None and empty["f1_undefined"] is True


def test_citation_precision_and_unsupported_claim_rate_undefined_guards() -> None:
    cp_ok = compute_citation_precision(7, 8)
    assert cp_ok["value"] == 0.875 and cp_ok["undefined_denominator"] is False
    cp_zero = compute_citation_precision(0, 0)
    assert cp_zero["value"] is None and cp_zero["undefined_denominator"] is True

    uc_ok = compute_unsupported_claim_rate(1, 10)
    assert uc_ok["value"] == 0.1 and uc_ok["undefined_denominator"] is False
    uc_zero = compute_unsupported_claim_rate(0, 0)
    assert uc_zero["value"] is None and uc_zero["undefined_denominator"] is True
