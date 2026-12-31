"""Opt-in bounded live AI provider verification harness (EXT-4).

Enforces strict zero-cost safety guards:
  - Requires explicit `--provider GEMINI|CLAUDE|OPENAI`, explicit `--model <id>`,
    and `--confirm-zero-cost`.
  - Reads credentials ONLY from environment variables (never CLI args, never printed).
  - Runs strictly 2 approved prompts against `tests/fixtures/public_sample_repo` with
    `max_retries=0` so unexpected retries cannot consume quota or incur charges.

Usage:
    GEMINI_API_KEY=... .\\.venv\\Scripts\\python.exe scripts/verify_live_ai_provider.py \
        --provider GEMINI --model <current-free-tier-model-id> --confirm-zero-cost
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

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
from analysis_core.ingestion.indexer import index_repository  # noqa: E402
from analysis_core.intelligence.api_extractor import extract_api_endpoints  # noqa: E402
from analysis_core.static_analysis.pipeline import run_static_analysis  # noqa: E402

_ENV_KEY_BY_PROVIDER = {
    "GEMINI": "GEMINI_API_KEY",
    "CLAUDE": "ANTHROPIC_API_KEY",
    "OPENAI": "OPENAI_API_KEY",
}
_SECRET_CHECK_RE = re.compile(
    r"(AIza[0-9A-Za-z\-_]{35}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|PRIVATE KEY)"
)
PROMPTS = (
    (
        "Explain the architecture of the analyzed sample repository "
        "and identify the supporting source files."
    ),
    "Recommend one maintainability improvement and provide the exact supporting source references.",
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Bounded 2-prompt live AI verification harness.")
    parser.add_argument("--provider", choices=("GEMINI", "CLAUDE", "OPENAI"), required=True)
    parser.add_argument(
        "--model",
        required=True,
        help="Explicit current model ID (no obsolete defaults).",
    )
    parser.add_argument("--confirm-zero-cost", action="store_true")
    args = parser.parse_args()

    if not args.confirm_zero_cost:
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "reason": (
                        "Pass --confirm-zero-cost only after confirming "
                        "zero-charge account configuration."
                    ),
                    "requests_sent": 0,
                }
            )
        )
        return 2

    env_var = _ENV_KEY_BY_PROVIDER[args.provider]
    api_key = os.environ.get(env_var, "").strip()
    if not api_key:
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "provider": args.provider,
                    "reason": f"Environment variable {env_var} is not configured.",
                    "requests_sent": 0,
                }
            )
        )
        return 2

    sample_dir = ROOT / "tests" / "fixtures" / "public_sample_repo"
    idx_res = index_repository(sample_dir)
    static_res = run_static_analysis(repo_root=sample_dir, indexed_files=idx_res.files)
    endpoints = extract_api_endpoints(repo_root=sample_dir, indexed_files=idx_res.files)

    symbols_by_file = {
        pr.file_path: [(s.qualified_name, s.start_line, s.end_line) for s in pr.symbols]
        for pr in static_res.parse_results
        if pr.symbols
    }
    chunks = chunk_repository_files(
        repo_root=sample_dir,
        indexed_files=idx_res.files,
        symbols_by_file=symbols_by_file,
    )
    for c in chunks:
        if _SECRET_CHECK_RE.search(c.chunk_text):
            print(
                json.dumps(
                    {
                        "status": "ABORTED",
                        "reason": f"Secret pattern detected in {c.file_path}",
                    }
                )
            )
            return 2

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
    bounds = {f.path: max(1, f.line_count) for f in idx_res.files if not f.is_binary}
    struct = {
        "languages": ["TypeScript"],
        "api_endpoints": [
            {"http_method": ep.http_method, "route_path": ep.route_path, "file_path": ep.file_path}
            for ep in endpoints
        ],
    }

    runs = []
    for prompt in PROMPTS:
        t0 = time.perf_counter()
        out = run_copilot_agent(
            CopilotAgentInput(
                question=prompt,
                project_name="public_sample_repo",
                chunks=chunk_dicts,
                file_line_bounds=bounds,
                structural_context=struct,
                allow_code_egress=True,
                require_external_llm=True,
                provider_name=args.provider,
                model_name=args.model,
                api_key=api_key,
                max_retries=0,
            )
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
        valid_cites = sum(
            1
            for cite in out.citations
            if cite.file_path in bounds
            and 1 <= cite.start_line <= cite.end_line <= bounds[cite.file_path]
        )
        runs.append(
            {
                "prompt": prompt,
                "latency_ms": elapsed_ms,
                "provider": out.provider,
                "model": out.model,
                "egress_used": out.egress_used,
                "mode": out.mode,
                "prompt_tokens": out.prompt_tokens,
                "completion_tokens": out.completion_tokens,
                "citations_total": len(out.citations),
                "citations_bounds_valid": valid_cites,
                "answer_chars": len(out.content),
            }
        )

    print(
        json.dumps(
            {"status": "LIVE_VERIFIED", "provider": args.provider, "runs": runs},
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
