"""Stage 11B.7 focused remediation regression tests (KI-014, KI-015, KI-016, taxonomy)."""

from __future__ import annotations

from pathlib import Path

from ai_core.copilot_agent import CopilotAgentInput, run_copilot_agent
from ai_core.embeddings import (
    embed_text_deterministic,
    extract_query_content_tokens,
    rank_chunks_hybrid,
)
from analysis_core.ingestion.indexer import index_repository
from analysis_core.intelligence.api_extractor import extract_api_endpoints
from analysis_core.recommendations.refactoring_engine import generate_refactoring_recommendations
from analysis_core.static_analysis.ecosystem_taxonomy import (
    canonical_dependency_key,
    normalize_ecosystem,
)
from analysis_core.static_analysis.metrics_analyzer import (
    DuplicationBlock,
    merge_duplication_blocks,
)
from analysis_core.static_analysis.pipeline import run_static_analysis


def test_ki014_express_router_aliases_nested_mounts_and_negative_controls(tmp_path: Path) -> None:
    repo = tmp_path / "express_aliases"
    (repo / "src" / "routes").mkdir(parents=True)
    (repo / "src" / "clients").mkdir(parents=True)

    # Custom alias with express.Router() (mirrors Stage 11B.6 KI-014 pattern)
    (repo / "src" / "routes" / "shipments.ts").write_text(
        'import express, { Request, Response } from "express";\n'
        "export const shipmentRouter = express.Router();\n"
        "export function listShipments(req: Request, res: Response) { res.json([]); }\n"
        'shipmentRouter.get("/shipments", listShipments);\n'
        'shipmentRouter.post("/shipments", (req: Request, res: Response) => {\n'
        "  res.status(201).json({});\n"
        "});\n",
        encoding="utf-8",
    )

    # Named Router() import + nested mounting under /api/v1/orders with auth middleware
    (repo / "src" / "routes" / "orders.ts").write_text(
        'import { Router } from "express";\n'
        "export const ordersRouter = Router();\n"
        'ordersRouter.get("/", getOrders);\n'
        'ordersRouter.delete("/:id", deleteOrder);\n',
        encoding="utf-8",
    )
    (repo / "src" / "routes" / "api.ts").write_text(
        'import { Router as SubRouter } from "express";\n'
        'import { ordersRouter } from "./orders";\n'
        "export const apiRouter = SubRouter();\n"
        'apiRouter.use("/orders", requireAuth, ordersRouter);\n',
        encoding="utf-8",
    )
    (repo / "src" / "server.ts").write_text(
        'import express from "express";\n'
        'import { apiRouter } from "./routes/api";\n'
        'import { shipmentRouter } from "./routes/shipments";\n'
        "const app = express();\n"
        'app.use("/api/v1", apiRouter);\n'
        'app.use(shipmentRouter);\n',
        encoding="utf-8",
    )

    # CommonJS require + module.exports router
    (repo / "src" / "routes" / "legacy.js").write_text(
        'const express = require("express");\n'
        "const healthRouter = express.Router();\n"
        'healthRouter.get("/healthz", healthHandler);\n'
        "module.exports = healthRouter;\n",
        encoding="utf-8",
    )
    (repo / "src" / "legacy_mount.js").write_text(
        'const express = require("express");\n'
        'const healthRouter = require("./routes/legacy");\n'
        "const legacyApp = express();\n"
        'legacyApp.use("/ops", healthRouter);\n',
        encoding="utf-8",
    )

    # Negative controls: unrelated HTTP clients/caches MUST produce 0 endpoints
    (repo / "src" / "clients" / "http.ts").write_text(
        'import axios from "axios";\n'
        "const client = createHttpClient();\n"
        "const cache = new Map();\n"
        'axios.get("/external/users");\n'
        'client.post("/internal/ping");\n'
        'cache.get("session");\n'
        'cache.delete("key");\n',
        encoding="utf-8",
    )

    idx = index_repository(repo)
    eps = extract_api_endpoints(repo_root=repo, indexed_files=idx.files)
    by_key = {(e.http_method, e.route_path): e for e in eps}

    assert ("GET", "/shipments") in by_key
    assert by_key[("GET", "/shipments")].handler_name == "listShipments"
    assert ("POST", "/shipments") in by_key
    assert by_key[("POST", "/shipments")].handler_name == "<inline>"
    assert ("GET", "/api/v1/orders") in by_key
    assert by_key[("GET", "/api/v1/orders")].auth_detected is True
    assert ("DELETE", "/api/v1/orders/:id") in by_key
    assert ("GET", "/ops/healthz") in by_key

    # Ensure zero false positives from unrelated clients/caches
    assert not any(
        p in {"/external/users", "/internal/ping", "/session", "/key"}
        for _, p in by_key
    )


def test_ki014_stage11b6_diagnostic_logistics_hub_regression() -> None:
    repo = Path("tests/benchmarks/held_out/repos/heldout_ts_logistics_hub")
    idx = index_repository(repo)
    eps = extract_api_endpoints(repo_root=repo, indexed_files=idx.files)
    keys = {(e.http_method, e.route_path) for e in eps}
    assert ("GET", "/shipments") in keys
    assert ("POST", "/shipments") in keys


def test_ki015_stopwords_collision_guard_cutoff_and_abstention() -> None:
    # Repository identifiers preserved while English stop-words are removed
    tokens = extract_query_content_tokens(
        "How does compute_dosage_risk work in this repository?"
    )
    assert "compute_dosage_risk" in tokens
    assert "dosage" in tokens
    assert "how" not in tokens and "does" not in tokens and "this" not in tokens

    chunks = [
        {
            "file_path": "src/utils/dosing.py",
            "start_line": 4,
            "end_line": 30,
            "symbol_name": "compute_dosage_risk",
            "snippet": "def compute_dosage_risk(age_years):\n    return 'HIGH'",
            "embedding": embed_text_deterministic("def compute_dosage_risk age_years HIGH"),
        },
        {
            "file_path": "package.json",
            "start_line": 1,
            "end_line": 5,
            "symbol_name": None,
            "snippet": '{"name": "demo-hub", "version": "1.0.0"}',
            "embedding": embed_text_deterministic('{"name": "demo-hub", "version": "1.0.0"}'),
        },
        {
            "file_path": "src/unrelated.py",
            "start_line": 1,
            "end_line": 5,
            "symbol_name": "format_banner",
            "snippet": "def format_banner(title):\n    return title.upper()",
            "embedding": embed_text_deterministic("def format_banner title upper"),
        },
    ]
    bounds = {
        "src/utils/dosing.py": 40,
        "package.json": 10,
        "src/unrelated.py": 10,
    }

    # Unanswerable query -> abstains with 0 citations
    unans_q = "What Stripe webhook secret header verifies invoice charges in this repo?"
    ranked_unans = rank_chunks_hybrid(
        query=unans_q,
        query_embedding=embed_text_deterministic(unans_q),
        candidates=chunks,
        top_k=4,
    )
    assert all(c["retrieval_score"] == 0.0 for c in ranked_unans)

    out_unans = run_copilot_agent(
        CopilotAgentInput(
            question=unans_q,
            project_name="Demo",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert "Insufficient repository evidence" in out_unans.content
    assert out_unans.citations == []
    assert out_unans.provider == "LOCAL_EXTRACTIVE"
    assert out_unans.egress_used is False

    # Answerable query -> cites dosing.py ONLY (zero filler package.json/unrelated.py citations)
    out_ans = run_copilot_agent(
        CopilotAgentInput(
            question="How does compute_dosage_risk calculate risk in this repo?",
            project_name="Demo",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert "Insufficient repository evidence" not in out_ans.content
    assert [c.file_path for c in out_ans.citations] == ["src/utils/dosing.py"]


def test_ki016_merge_duplication_blocks_all_window_geometries(tmp_path: Path) -> None:
    # Overlapping + adjacent + nested + disjoint pairs
    blocks = [
        DuplicationBlock("a.ts", 2, "a.ts", 35, 6),   # 2..7 <-> 35..40
        DuplicationBlock("a.ts", 3, "a.ts", 36, 6),   # overlapping
        DuplicationBlock("a.ts", 4, "a.ts", 37, 4),   # nested
        DuplicationBlock("a.ts", 8, "a.ts", 41, 6),   # adjacent (8 == 7+1, 41 == 40+1)
        DuplicationBlock("a.ts", 80, "a.ts", 120, 6), # disjoint in same file
    ]
    merged = merge_duplication_blocks(blocks)
    assert len(merged) == 2
    assert (merged[0].line_a, merged[0].line_b, merged[0].line_count) == (2, 35, 12)
    assert (merged[1].line_a, merged[1].line_b, merged[1].line_count) == (80, 120, 6)

    # Diagnostic Stage 11B.6 tariffCalc.ts collapses 11 overlapping windows into 1 card
    repo = Path("tests/benchmarks/held_out/repos/heldout_ts_logistics_hub")
    idx = index_repository(repo)
    static_res = run_static_analysis(repo_root=repo, indexed_files=idx.files)
    recs = generate_refactoring_recommendations(static_result=static_res, security_findings=[])
    dup_recs = [r for r in recs if r.category == "DUPLICATION"]
    assert len(dup_recs) == 1

    # Non-identical repeated code produces 0 duplication cards
    clean_repo = tmp_path / "non_identical"
    clean_repo.mkdir()
    (clean_repo / "calc.ts").write_text(
        "export function alpha(x: number): number {\n"
        "  const a = x + 1;\n  const b = a * 2;\n  const c = b - 3;\n"
        "  const d = c + 4;\n  const e = d * 5;\n  return e;\n}\n"
        "export function beta(y: number): number {\n"
        "  const p = y + 10;\n  const q = p * 20;\n  const r = q - 30;\n"
        "  const s = r + 40;\n  const t = s * 50;\n  return t;\n}\n",
        encoding="utf-8",
    )
    c_idx = index_repository(clean_repo)
    c_static = run_static_analysis(repo_root=clean_repo, indexed_files=c_idx.files)
    assert len(c_static.quality_analysis.duplications) == 0


def test_canonical_dependency_ecosystem_taxonomy() -> None:
    assert normalize_ecosystem("python").canonical == "PyPI"
    assert normalize_ecosystem("PyPI").purl_type == "pypi"
    assert normalize_ecosystem("  javascript ").canonical == "npm"
    assert normalize_ecosystem("TypeScript").original == "TypeScript"
    assert normalize_ecosystem("yarn").canonical == "npm"
    assert normalize_ecosystem("rust").canonical == "Cargo"

    unk = normalize_ecosystem("CustomInternalReg")
    assert unk.is_known is False
    assert unk.canonical == "CustomInternalReg"
    assert unk.purl_type is None

    # Cross-language package name collision must remain distinct
    assert canonical_dependency_key("python", "requests") != canonical_dependency_key(
        "javascript", "requests"
    )
    assert canonical_dependency_key("python", "my-pkg") == canonical_dependency_key(
        "PyPI", "my_pkg"
    )
    assert canonical_dependency_key("javascript", "chalk") == canonical_dependency_key(
        "npm", "chalk"
    )
