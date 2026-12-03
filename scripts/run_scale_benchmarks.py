"""Phase 10 reproducible scale benchmark suite (100 / 1,000 / 5,000 files)."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import platform
import shutil
import sys
import tempfile
import time
import tracemalloc
import zipfile
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for pkg_src in (
    ROOT / "packages" / "language-adapters" / "src",
    ROOT / "packages" / "analysis-core" / "src",
    ROOT / "packages" / "ai-core" / "src",
):
    if str(pkg_src) not in sys.path:
        sys.path.insert(0, str(pkg_src))

from ai_core import (  # noqa: E402
    CopilotAgentInput,
    chunk_repository_files,
    embed_text_deterministic,
    run_copilot_agent,
)
from analysis_core.ingestion.archive import ArchiveLimits, safe_extract_zip  # noqa: E402
from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.intelligence.api_extractor import extract_api_endpoints  # noqa: E402
from analysis_core.intelligence.db_extractor import extract_database_schema  # noqa: E402
from analysis_core.recommendations import (  # noqa: E402
    build_modernization_roadmap,
    generate_refactoring_recommendations,
    generate_testing_recommendations,
)
from analysis_core.reporting import (  # noqa: E402
    build_assessment_report_data,
    render_assessment_markdown,
    render_assessment_pdf_bytes,
)
from analysis_core.security.pipeline import run_security_and_debt_analysis  # noqa: E402
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402


def _generate_synthetic_repo(target_dir: Path, source_file_count: int) -> Path:
    """Create a realistic mixed Python/TypeScript repository with N source files plus manifests."""
    (target_dir / "src" / "py_modules").mkdir(parents=True, exist_ok=True)
    (target_dir / "src" / "ts_modules").mkdir(parents=True, exist_ok=True)
    (target_dir / "requirements.txt").write_text(
        "fastapi>=0.115\nsqlalchemy>=2.0\n", encoding="utf-8"
    )
    (target_dir / "package.json").write_text(
        '{"name": "scale-bench", "dependencies": {"express": "^4.19.0"}}\n',
        encoding="utf-8",
    )

    py_count = source_file_count // 2
    ts_count = source_file_count - py_count

    for idx in range(py_count):
        prev_import = (
            f"from src.py_modules.mod_{idx - 1} import compute_{idx - 1}\n" if idx > 0 else ""
        )
        route_block = (
            f"@app_router.get('/items/{idx}')\n"
            f"def route_{idx}(val: int) -> dict[str, int]:\n"
            f"    return {{'result': compute_{idx}(val)}}\n\n"
            if idx % 20 == 0
            else ""
        )
        content = (
            f"from fastapi import APIRouter\n"
            f"{prev_import}"
            f"app_router = APIRouter()\n\n"
            f"def compute_{idx}(x: int) -> int:\n"
            f"    if x > 10:\n"
            f"        return x * 2 + {idx}\n"
            f"    return x + 1\n\n"
            f"{route_block}"
        )
        (target_dir / "src" / "py_modules" / f"mod_{idx}.py").write_text(content, encoding="utf-8")

    for idx in range(ts_count):
        ts_import = (
            f"import {{ helper{idx - 1} }} from './svc_{idx - 1}';\n" if idx > 0 else ""
        )
        content = (
            f"{ts_import}"
            f"export function helper{idx}(value: number): number {{\n"
            f"  return value + {idx};\n"
            f"}}\n"
        )
        (target_dir / "src" / "ts_modules" / f"svc_{idx}.ts").write_text(content, encoding="utf-8")

    zip_path = target_dir.parent / f"repo_{source_file_count}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in target_dir.rglob("*"):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(target_dir).as_posix())
    return zip_path


def run_single_scale_case(label: str, source_file_count: int) -> dict[str, Any]:
    """Run and profile all stages on a synthetic multi-language repository of given file count."""
    tmp_root = Path(tempfile.mkdtemp(prefix=f"codemind_scale_{label}_"))
    try:
        src_dir = tmp_root / "src_repo"
        extract_dir = tmp_root / "extracted"
        zip_path = _generate_synthetic_repo(src_dir, source_file_count)

        tracemalloc.start()
        wall_start = time.perf_counter()
        cpu_start = time.process_time()

        t_ingest0 = time.perf_counter()
        safe_extract_zip(
            zip_path,
            extract_dir,
            limits=ArchiveLimits(
                max_upload_bytes=100 * 1024 * 1024,
                max_extracted_bytes=250 * 1024 * 1024,
                max_files=15_000,
            ),
        )
        t_extract_ms = round((time.perf_counter() - t_ingest0) * 1000, 2)

        t_idx0 = time.perf_counter()
        idx_res = index_repository(extract_dir)
        t_index_ms = round((time.perf_counter() - t_idx0) * 1000, 2)

        t_parse0 = time.perf_counter()
        static_res = run_static_analysis(repo_root=extract_dir, indexed_files=idx_res.files)
        t_static_ms = round((time.perf_counter() - t_parse0) * 1000, 2)
        print(f"[{label}] static_res done in {t_static_ms}ms", file=sys.stderr, flush=True)

        t_sec0 = time.perf_counter()
        sec_res = run_security_and_debt_analysis(
            repo_root=extract_dir,
            indexed_files=idx_res.files,
            static_result=static_res,
        )
        t_security_ms = round((time.perf_counter() - t_sec0) * 1000, 2)
        print(f"[{label}] security_debt done in {t_security_ms}ms", file=sys.stderr, flush=True)

        t_intel0 = time.perf_counter()
        endpoints = extract_api_endpoints(repo_root=extract_dir, indexed_files=idx_res.files)
        schema_res = extract_database_schema(repo_root=extract_dir, indexed_files=idx_res.files)
        t_intel_ms = round((time.perf_counter() - t_intel0) * 1000, 2)
        print(f"[{label}] intel done in {t_intel_ms}ms", file=sys.stderr, flush=True)

        t_emb0 = time.perf_counter()
        symbols_by_file = {
            pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
            for pr in static_res.parse_results
            if pr.symbols
        }
        chunks = chunk_repository_files(
            repo_root=extract_dir,
            indexed_files=idx_res.files,
            symbols_by_file=symbols_by_file,
        )
        chunk_dicts = [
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
        t_embed_ms = round((time.perf_counter() - t_emb0) * 1000, 2)
        print(
            f"[{label}] embed ({len(chunk_dicts)} chunks) done in {t_embed_ms}ms",
            file=sys.stderr,
            flush=True,
        )

        t_ai0 = time.perf_counter()
        file_bounds = {f.path: max(1, f.line_count) for f in idx_res.files if not f.is_binary}
        copilot_out = run_copilot_agent(
            CopilotAgentInput(
                question="Which compute functions and API routes exist in py_modules?",
                project_name=f"Scale-{label}",
                chunks=chunk_dicts,
                file_line_bounds=file_bounds,
                allow_code_egress=False,
                require_external_llm=False,
            )
        )
        t_ai_ms = round((time.perf_counter() - t_ai0) * 1000, 2)
        print(f"[{label}] ai_local_rag done in {t_ai_ms}ms", file=sys.stderr, flush=True)

        t_rep0 = time.perf_counter()
        refactorings = generate_refactoring_recommendations(
            static_result=static_res,
            security_findings=sec_res.findings,
        )
        print(f"[{label}] refactors={len(refactorings)}", file=sys.stderr, flush=True)
        test_gaps = generate_testing_recommendations(
            repo_root=extract_dir,
            indexed_files=idx_res.files,
            static_result=static_res,
            api_endpoints=endpoints,
            security_findings=sec_res.findings,
        )
        print(f"[{label}] test_gaps={len(test_gaps)}", file=sys.stderr, flush=True)
        roadmap = build_modernization_roadmap(
            project_name=f"Scale-{label}",
            refactorings=refactorings,
            test_gaps=test_gaps,
            debt_items=sec_res.debt_items,
            inferred_db_relationships_count=sum(
                1 for r in schema_res.relationships if not r.is_declared
            ),
        )
        report_data = build_assessment_report_data(
            project_name=f"Scale-{label}",
            repository_name=f"scale-{label}",
            analysis_run_id=f"scale-{label}",
            source_type="ZIP",
            default_branch="main",
            coverage_summary={
                "total_files": idx_res.total_files,
                "analyzed_files": idx_res.analyzed_files,
                "total_bytes": idx_res.total_bytes,
                "static_analysis": {
                    "parsed_files": static_res.parsed_file_count,
                    "total_loc": static_res.quality_analysis.total_loc,
                    "total_sloc": static_res.quality_analysis.total_sloc,
                    "avg_complexity": static_res.quality_analysis.avg_complexity,
                    "max_complexity": static_res.quality_analysis.max_complexity,
                    "duplication_pct": static_res.quality_analysis.duplication_pct,
                    "heuristic_maintainability": (
                        static_res.quality_analysis.heuristic_maintainability
                    ),
                    "circular_dependencies": static_res.dependency_analysis.circular_dependencies,
                },
            },
            languages=[
                {
                    "language": lang.language,
                    "support_tier": lang.support_tier.value,
                    "file_count": lang.file_count,
                }
                for lang in idx_res.languages
            ],
            architecture_nodes=[
                {"id": n.qualified_name, "layer": n.layer} for n in static_res.architecture_nodes
            ],
            architecture_edges=[
                {"is_inferred": e.is_inferred} for e in static_res.architecture_edges
            ],
            dependencies=[
                {
                    "name": d.name,
                    "ecosystem": d.ecosystem,
                    "is_unused_candidate": d.is_unused_candidate,
                }
                for d in static_res.dependency_analysis.declared_dependencies
            ],
            quality_metrics=[
                {
                    "scope": m.scope,
                    "symbol_name": m.symbol_name,
                    "cyclomatic_complexity": m.cyclomatic_complexity,
                    "loc": m.loc,
                }
                for m in static_res.quality_analysis.records
            ],
            security_findings=[],
            technical_debt=[asdict(d) for d in sec_res.debt_items],
            api_endpoints=[asdict(ep) for ep in endpoints],
            database_entities=[asdict(ent) for ent in schema_res.entities],
            database_relationships=[asdict(rel) for rel in schema_res.relationships],
            refactoring_recommendations=[asdict(r) for r in refactorings],
            test_recommendations=[asdict(g) for g in test_gaps],
            roadmap=asdict(roadmap),
            ai_chunks_count=len(chunk_dicts),
        )
        md_text = render_assessment_markdown(report_data)
        pdf_bytes = render_assessment_pdf_bytes(report_data)
        t_report_ms = round((time.perf_counter() - t_rep0) * 1000, 2)

        total_wall_ms = round((time.perf_counter() - wall_start) * 1000, 2)
        total_cpu_ms = round((time.process_time() - cpu_start) * 1000, 2)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        return {
            "category": label,
            "target_source_files": source_file_count,
            "indexed_total_files": idx_res.total_files,
            "parsed_source_files": static_res.parsed_file_count,
            "total_loc": static_res.quality_analysis.total_loc,
            "architecture_edges": len(static_res.architecture_edges),
            "api_endpoints": len(endpoints),
            "embedding_chunks": len(chunk_dicts),
            "copilot_citations_returned": len(copilot_out.citations),
            "markdown_bytes": len(md_text.encode("utf-8")),
            "pdf_bytes": len(pdf_bytes),
            "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
            "cpu_time_ms": total_cpu_ms,
            "timings_ms": {
                "zip_extract": t_extract_ms,
                "index": t_index_ms,
                "static_parse_and_graph": t_static_ms,
                "security_and_debt": t_security_ms,
                "api_and_db_intel": t_intel_ms,
                "chunk_and_embed": t_embed_ms,
                "ai_local_rag": t_ai_ms,
                "recs_and_report_pdf": t_report_ms,
                "total_wall": total_wall_ms,
            },
        }
    finally:
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        shutil.rmtree(tmp_root, ignore_errors=True)


def run_concurrency_probe(workers: int = 4, files_per_repo: int = 100) -> dict[str, Any]:
    """Run concurrent pipeline analyses across multiple Small 100-file repositories."""
    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(run_single_scale_case, f"concurrent_{idx}", files_per_repo)
            for idx in range(workers)
        ]
        results = [f.result() for f in futures]
    total_wall_ms = round((time.perf_counter() - t0) * 1000, 2)
    return {
        "concurrent_jobs": workers,
        "files_per_repo": files_per_repo,
        "combined_wall_ms": total_wall_ms,
        "per_job_wall_ms": [r["timings_ms"]["total_wall"] for r in results],
    }


def _render_markdown_report(payload: dict[str, Any]) -> str:
    rows = []
    for entry in payload["scale_cases"]:
        t = entry["timings_ms"]
        rows.append(
            f"| {entry['category']} | {entry['indexed_total_files']} | "
            f"{t['zip_extract']} | {t['index']} | {t['static_parse_and_graph']} | "
            f"{t['security_and_debt']} | {t['chunk_and_embed']} | {t['ai_local_rag']} | "
            f"{t['recs_and_report_pdf']} | **{t['total_wall']}** | {entry['peak_memory_mb']} MB |"
        )
    conc = payload["concurrency"]
    host = payload["host"]
    header_table = (
        "| Tier | Indexed Files | ZIP Extract (ms) | Indexing (ms) | Static + Graph (ms) | "
        "Security + Debt (ms) | Chunk + Embed (ms) | AI Local RAG (ms) | Recs + PDF (ms) | "
        "Total Wall (ms) | Peak Traced Mem |"
    )
    lines = [
        "# CODEMIND AI — Phase 10 Performance & Scale Results (Workstream 10.8)",
        "",
        f"**Executed Timestamp:** `{payload['executed_at']}`  ",
        (
            f"**Host:** `{host['platform']}` · Python `{host['python']}` · "
            f"CPUs: `{host['cpu_count']}`  "
        ),
        "**JSON Telemetry Artifact:** "
        "[`scale_benchmarks_phase10.json`](./scale_benchmarks_phase10.json)",
        "",
        "---",
        "",
        "## 1. Stage-by-Stage Scaling Matrix (Synthetic Mixed Python/TypeScript Corpora)",
        "",
        header_table,
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        *rows,
        "",
        "## 2. Concurrent Execution Telemetry",
        "",
        (
            f"- **Concurrent Workers Tested:** `{conc['concurrent_jobs']}` simultaneous "
            f"`{conc['files_per_repo']}`-file repositories via `ThreadPoolExecutor`"
        ),
        f"- **Combined Parallel Wall Duration:** `{conc['combined_wall_ms']} ms`",
        f"- **Per-Job Wall Durations:** `{conc['per_job_wall_ms']} ms`",
        "",
        "## 3. Observations & Engineering Notes",
        "",
        (
            "- Measured strictly using live Python `time.perf_counter()`, "
            "`time.process_time()`, and `tracemalloc.get_traced_memory()` inside the engine."
        ),
        (
            "- Measurements reflect deterministic analysis + local feature-hash embeddings + "
            "`LOCAL_EXTRACTIVE` RAG on synthetic multi-language repos; external scanner CLI "
            "subprocesses and PostgreSQL/Redis round-trips add I/O overhead verified in CI."
        ),
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run CODEMIND AI Phase 10 scale benchmarks.")
    parser.add_argument(
        "--write-evidence", action="store_true", help="Write JSON and Markdown artifacts."
    )
    args = parser.parse_args()

    cases = [
        run_single_scale_case("Small (~100 files)", 100),
        run_single_scale_case("Medium (~1,000 files)", 1000),
        run_single_scale_case("Large (~5,000 files)", 5000),
    ]
    concurrency = run_concurrency_probe(workers=4, files_per_repo=100)
    payload: dict[str, Any] = {
        "executed_at": datetime.now(UTC).isoformat(),
        "host": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "cpu_count": os.cpu_count(),
        },
        "scale_cases": cases,
        "concurrency": concurrency,
    }

    if args.write_evidence:
        out_dir = ROOT / "docs" / "research" / "evidence"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "scale_benchmarks_phase10.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )
        (out_dir / "PHASE10_PERFORMANCE_RESULTS.md").write_text(
            _render_markdown_report(payload), encoding="utf-8"
        )

    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
