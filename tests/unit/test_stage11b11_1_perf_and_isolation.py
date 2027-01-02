"""Stage 11B.11.1 tests for sparse cosine equivalence, cache isolation, and B5.2 speed."""

from __future__ import annotations

import math

from ai_core.copilot_agent import CopilotAgentInput, run_copilot_agent
from ai_core.embeddings import (
    clear_retrieval_index_cache,
    cosine_similarity,
    embed_text_deterministic,
    get_retrieval_index_cache_stats,
    rank_chunks_hybrid,
)


def _make_chunks(tag: str, count: int = 20) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for i in range(count):
        snip = f"def {tag}_func_{i}(payload):\n    return payload.get('key_{i}')\n"
        rows.append(
            {
                "file_path": f"src/{tag}_{i}.py",
                "start_line": 1,
                "end_line": 3,
                "symbol_name": f"{tag}_func_{i}",
                "snippet": snip,
                "source_type": "IMPLEMENTATION",
                "embedding": embed_text_deterministic(snip),
            }
        )
    return rows


def test_cached_and_uncached_ranking_are_numerically_identical() -> None:
    clear_retrieval_index_cache()
    chunks = _make_chunks("alpha", 15)
    q = "How does alpha_func_7 process payload?"
    qv = embed_text_deterministic(q)

    uncached = rank_chunks_hybrid(
        query=q, query_embedding=qv, candidates=chunks, top_k=5, project_name="alpha"
    )
    assert get_retrieval_index_cache_stats()["entries"] == 0

    cold = rank_chunks_hybrid(
        query=q,
        query_embedding=qv,
        candidates=chunks,
        top_k=5,
        project_name="alpha",
        cache_scope="ws1:proj1:run1",
    )
    warm = rank_chunks_hybrid(
        query=q,
        query_embedding=qv,
        candidates=chunks,
        top_k=5,
        project_name="alpha",
        cache_scope="ws1:proj1:run1",
    )
    stats = get_retrieval_index_cache_stats()
    assert stats["misses"] == 1
    assert stats["hits"] == 1

    from ai_core.embeddings import extract_query_profile

    prof = extract_query_profile(q, project_name="alpha")
    eff_qv = embed_text_deterministic(" ".join(prof["substantive_tokens"]))

    for a, b, c in zip(uncached, cold, warm, strict=True):
        assert a["file_path"] == b["file_path"] == c["file_path"]
        assert math.isclose(a["retrieval_score"], b["retrieval_score"], abs_tol=1e-4)
        assert math.isclose(b["retrieval_score"], c["retrieval_score"], abs_tol=1e-9)
        # Verify sparse cosine matches dense cosine_similarity on identical effective query vector
        assert math.isclose(
            a["raw_cosine_score"],
            round(max(0.0, cosine_similarity(eff_qv, a["embedding"])), 4),
            abs_tol=1e-4,
        )


def test_tenant_cache_isolation_and_content_invalidation() -> None:
    clear_retrieval_index_cache()
    chunks_ws1 = _make_chunks("secret_ws1", 4)
    chunks_ws2 = [
        {
            "file_path": f"src/calendar_{i}.py",
            "start_line": 1,
            "end_line": 3,
            "symbol_name": f"render_day_{i}",
            "snippet": f"def render_day_{i}(dt):\n    return str(dt)\n",
            "source_type": "IMPLEMENTATION",
            "embedding": embed_text_deterministic(f"def render_day_{i}(dt):\n    return str(dt)\n"),
        }
        for i in range(4)
    ]

    out1 = run_copilot_agent(
        CopilotAgentInput(
            question="How does secret_ws1_func_1 work?",
            project_name="ws1",
            chunks=chunks_ws1,
            file_line_bounds={str(c["file_path"]): 10 for c in chunks_ws1},
            cache_scope="ws1:p1:r1",
            allow_code_egress=False,
        )
    )
    out2 = run_copilot_agent(
        CopilotAgentInput(
            question="How does secret_ws1_func_1 work?",
            project_name="ws2",
            chunks=chunks_ws2,
            file_line_bounds={str(c["file_path"]): 10 for c in chunks_ws2},
            cache_scope="ws2:p2:r2",
            allow_code_egress=False,
        )
    )
    assert out1.response_state == "ANSWERED"
    assert out2.response_state == "INSUFFICIENT_EVIDENCE"
    assert out2.citations == []
    assert "secret_ws1" not in " ".join(c.file_path for c in out2.citations)

    # Bounded LRU eviction check (maxsize = 32)
    for idx in range(40):
        rank_chunks_hybrid(
            query="alpha",
            query_embedding=embed_text_deterministic("alpha"),
            candidates=chunks_ws2,
            cache_scope=f"ws:{idx}:r1",
        )
    assert get_retrieval_index_cache_stats()["entries"] <= 32
    clear_retrieval_index_cache()
    assert get_retrieval_index_cache_stats()["entries"] == 0
