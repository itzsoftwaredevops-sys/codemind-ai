"""Unit tests for Stage 11B.5/11B.5.1/11B.6 research evaluation metrics, splits, and rubric."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from scripts.run_research_evaluation import (
    aggregate_prf1_micro_macro,
    compute_abstention_metrics,
    compute_citation_precision,
    compute_citation_structural_metrics,
    compute_exact_match_accuracy,
    compute_mrr,
    compute_prf1_from_sequences,
    compute_prf1_strict,
    compute_retrieval_recall_at_k,
    compute_unsupported_claim_rate,
    summarize_semantic_support_classes,
    wilson_ci_95,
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


def test_stage_11b6_hand_calculated_metric_edge_cases() -> None:
    # 1. Perfect match
    perf = compute_prf1_strict({("a",), ("b",)}, {("a",), ("b",)})
    assert (perf["tp"], perf["fp"], perf["fn"]) == (2, 0, 0)
    assert (perf["precision"], perf["recall"], perf["f1"]) == (1.0, 1.0, 1.0)

    # 2. No true positives
    no_tp = compute_prf1_strict({("a",)}, {("b",)})
    assert (no_tp["tp"], no_tp["fp"], no_tp["fn"]) == (0, 1, 1)
    assert no_tp["precision"] == 0.0 and no_tp["recall"] == 0.0
    assert no_tp["f1"] is None and no_tp["f1_undefined"] is True

    # 3. Empty expected set with non-empty prediction
    empty_exp = compute_prf1_strict(set(), {("fp1",)})
    assert empty_exp["precision"] == 0.0 and empty_exp["recall"] is None
    assert empty_exp["recall_undefined"] is True and empty_exp["f1_undefined"] is True

    # 4. Empty prediction set with non-empty expected
    empty_pred = compute_prf1_strict({("fn1",)}, set())
    assert empty_pred["precision"] is None and empty_pred["precision_undefined"] is True
    assert empty_pred["recall"] == 0.0 and empty_pred["f1_undefined"] is True

    # 5. Both sets empty
    both_empty = compute_prf1_strict(set(), set())
    assert both_empty["precision"] is None and both_empty["recall"] is None
    assert both_empty["f1"] is None

    # 6. Duplicate predictions
    dups = compute_prf1_from_sequences([("a",), ("b",)], [("a",), ("a",), ("c",)])
    assert (dups["raw_prediction_count"], dups["unique_prediction_count"]) == (3, 2)
    assert dups["duplicate_predictions"] == 1
    assert (dups["tp"], dups["fp"], dups["fn"]) == (1, 1, 1)

    # 7 & 8. Invalid citation path & out-of-range line reference
    bounds = {"src/a.py": 10, "src/b.py": 5}
    struct = compute_citation_structural_metrics(
        [
            {"file_path": "src/a.py", "start_line": 2, "end_line": 8},
            {"file_path": "missing/file.py", "start_line": 1, "end_line": 2},
            {"file_path": "src/b.py", "start_line": 1, "end_line": 99},
            {"file_path": "src/a.py", "start_line": 7, "end_line": 3},
        ],
        bounds,
    )
    assert struct["evaluated_citations"] == 4
    assert struct["path_valid_count"] == 3
    assert struct["line_range_valid_count"] == 1
    assert struct["citation_path_validity"] == 0.75
    assert struct["citation_line_range_validity"] == 0.25

    # 9. Unanswered query (0 citations -> undefined denominator)
    zero_cites = compute_citation_structural_metrics([], bounds)
    assert zero_cites["citation_path_validity"] is None
    assert zero_cites["undefined_denominator"] is True

    # 10. Correct & missed abstentions
    abst = compute_abstention_metrics([(True, True), (True, False), (False, False), (False, True)])
    assert (abst["tp"], abst["fp"], abst["fn"], abst["tn"]) == (1, 1, 1, 1)
    assert (abst["precision"], abst["recall"], abst["f1"]) == (0.5, 0.5, 0.5)

    # 11. Unsupported answer & 6 semantic classes
    ucr = compute_unsupported_claim_rate(3, 5)
    assert ucr["value"] == 0.6 and ucr["undefined_denominator"] is False
    sem = summarize_semantic_support_classes(
        ["FULLY SUPPORTED", "UNSUPPORTED", "UNSUPPORTED", "CONTRADICTED", "NOT APPLICABLE"]
    )
    assert sem["counts"]["UNSUPPORTED"] == 2
    assert sem["counts"]["INSUFFICIENT EVIDENCE"] == 0
    assert sem["unknown_labels"] == []

    # 12. Multiple relevant retrieval results (Recall@K & MRR with duplicate ranks)
    rec_k = compute_retrieval_recall_at_k(
        ["a.py", "b.py", "c.py"],
        ["x.py", "a.py", "a.py", "b.py"],
        3,
    )
    assert rec_k["hits"] == 2 and rec_k["value"] == 0.6667
    mrr = compute_mrr(
        [
            (["a.py", "b.py"], ["x.py", "a.py", "b.py"]),  # RR = 0.5
            (["c.py"], ["c.py", "d.py"]),                  # RR = 1.0
            ([], ["x.py"]),                                # excluded
            (["z.py"], ["x.py", "y.py"]),                  # RR = 0.0
        ]
    )
    assert mrr["evaluated_queries"] == 3 and mrr["excluded_empty_relevant"] == 1
    assert mrr["value"] == 0.5

    # Exact match, micro/macro aggregation, and Wilson CI gating
    em = compute_exact_match_accuracy(2, 3)
    assert em["value"] == 0.6667
    agg = aggregate_prf1_micro_macro([perf, empty_exp])
    assert agg["micro"]["tp"] == 2 and agg["micro"]["fp"] == 1 and agg["micro"]["fn"] == 0
    assert agg["macro"]["f1_defined_n"] == 1 and agg["macro"]["total_cases"] == 2
    assert wilson_ci_95(4, 5, min_n=10)["computed"] is False
    ci_ok = wilson_ci_95(8, 10, min_n=10)
    assert ci_ok["computed"] is True and 0.0 <= ci_ok["low"] < ci_ok["high"] <= 1.0


def test_dataset_registry_v2_zero_held_out_file_hash_overlap() -> None:
    reg_v2 = json.loads(
        (ROOT / "docs" / "research" / "DATASET_REGISTRY_V2.json").read_text("utf-8")
    )
    assert reg_v2["schema_version"] == "2.0.0"

    def _dir_hashes(rel: str) -> set[str]:
        base = ROOT / rel
        return {
            hashlib.sha256(p.read_bytes()).hexdigest()
            for p in base.rglob("*")
            if p.is_file()
        }

    dev_val_hashes: set[str] = set()
    dev_val_hashes |= _dir_hashes("tests/fixtures/public_sample_repo")
    for name in ("py_fastapi_service", "ts_express_prisma", "js_mixed_controls"):
        dev_val_hashes |= _dir_hashes(f"tests/benchmarks/repos/{name}")

    held_out_hashes: set[str] = set()
    for name in (
        "heldout_py_clinical_ledger",
        "heldout_ts_logistics_hub",
        "heldout_js_clean_control",
    ):
        h = _dir_hashes(f"tests/benchmarks/held_out/repos/{name}")
        assert len(h) >= 4
        assert h.isdisjoint(held_out_hashes), f"Overlap within held-out for {name}"
        held_out_hashes |= h

    assert dev_val_hashes.isdisjoint(held_out_hashes)
