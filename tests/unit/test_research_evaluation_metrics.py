"""Unit tests for Stage 11B.5/11B.5.1 research evaluation metrics, splits, and rubric."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from scripts.run_research_evaluation import (
    compute_citation_precision,
    compute_prf1_strict,
    compute_unsupported_claim_rate,
)

ROOT = Path(__file__).resolve().parents[2]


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


def test_dataset_registry_schema_no_leakage_and_blank_worksheet() -> None:
    reg_path = ROOT / "docs" / "research" / "DATASET_REGISTRY.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    datasets = registry["datasets"]
    required_fields = {
        "dataset_id",
        "source_and_ownership",
        "license",
        "language",
        "framework",
        "revision",
        "file_count",
        "lines_of_code",
        "expected_supported_capabilities",
        "ground_truth_source",
        "annotation_method",
        "known_limitations",
        "dataset_split",
    }
    valid_splits = {"DEVELOPMENT", "VALIDATION", "HELD_OUT", "REAL_WORLD_PUBLIC"}

    seen_ids: set[str] = set()
    seen_revs: set[str] = set()
    present_splits: set[str] = set()
    for entry in datasets:
        assert required_fields.issubset(entry.keys())
        assert entry["dataset_split"] in valid_splits
        assert entry["dataset_id"] not in seen_ids
        assert entry["revision"] not in seen_revs
        seen_ids.add(entry["dataset_id"])
        seen_revs.add(entry["revision"])
        present_splits.add(entry["dataset_split"])
    assert present_splits == valid_splits

    ws_path = ROOT / "docs" / "research" / "CITATION_REVIEW_WORKSHEET.csv"
    with ws_path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert len(rows) == 1  # Header only — zero fabricated review rows
    for col in (
        "citation_path_valid",
        "citation_line_range_valid",
        "semantic_support_class",
        "appropriate_abstention_0_1",
        "provider_attribution_accurate_0_1",
    ):
        assert col in rows[0]
