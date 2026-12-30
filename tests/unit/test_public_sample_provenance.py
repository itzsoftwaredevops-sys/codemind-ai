"""Provenance verification for the public landing-page sample repository payload."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "public_sample_repo"
SAMPLE_JSON = ROOT / "apps" / "web" / "src" / "data" / "public-sample.json"
GENERATOR_PATH = ROOT / "scripts" / "generate_public_sample.py"


def _load_generator():
    spec = importlib.util.spec_from_file_location("generate_public_sample", GENERATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_public_sample_matches_fresh_analyzer_run() -> None:
    """Committed public-sample.json must match a fresh deterministic analyzer execution."""
    mod = _load_generator()
    fresh = mod.build_public_sample_payload()
    committed = json.loads(SAMPLE_JSON.read_text(encoding="utf-8"))

    assert committed == fresh
    assert committed["is_isolated_static_fixture"] is True
    assert committed["label"] == "Sample repository"
    assert committed["fixture_source"] == "tests/fixtures/public_sample_repo"
    assert committed["summary"]["files_indexed"] == 5
    assert committed["summary"]["modules_parsed"] == 4
    assert committed["summary"]["internal_edges"] == 3
    assert committed["summary"]["api_endpoints"] == 2
    assert all(ep["handler_name"] == "<inline>" for ep in committed["endpoints"])


def test_public_sample_evidence_excerpts_match_fixture_source() -> None:
    """Every walkthrough step excerpt must exist verbatim at the cited line numbers."""
    committed = json.loads(SAMPLE_JSON.read_text(encoding="utf-8"))
    steps = committed["steps"]
    assert len(steps) == 5

    for step in steps:
        rel_path = step["evidence_file"]
        source_file = FIXTURE_DIR / rel_path
        assert source_file.is_file(), f"Missing fixture file: {rel_path}"
        lines = source_file.read_text(encoding="utf-8").splitlines()
        excerpt = step["excerpt"]
        assert excerpt, f"Empty excerpt in step {step['id']}"
        for entry in excerpt:
            line_no = entry["line"]
            assert 1 <= line_no <= len(lines), f"Line out of range: {rel_path}:{line_no}"
            assert entry["text"] == lines[line_no - 1], (
                f"Excerpt mismatch at {rel_path}:{line_no}"
            )
