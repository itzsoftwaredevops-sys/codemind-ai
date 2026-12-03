"""Unit tests for Phase 6 ai-core chunking, embeddings, providers, and LangGraph agent."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from ai_core import (
    EMBEDDING_DIM,
    ClaudeProvider,
    CopilotAgentInput,
    CopilotPolicyError,
    GeminiProvider,
    OpenAIProvider,
    chunk_repository_files,
    embed_text_deterministic,
    rank_chunks_hybrid,
    run_copilot_agent,
)


@dataclass
class _StubFile:
    path: str
    language: str
    size_bytes: int
    is_binary: bool = False
    is_ignored: bool = False


def test_chunk_redaction_and_hybrid_retrieval(tmp_path: Path) -> None:
    auth_file = tmp_path / "src" / "auth.py"
    auth_file.parent.mkdir(parents=True)
    auth_file.write_text(
        'API_SECRET = "super-secret-value-999"\n'
        "def verify_jwt_token(token: str) -> bool:\n"
        "    return bool(token)\n",
        encoding="utf-8",
    )
    math_file = tmp_path / "src" / "math_utils.py"
    math_file.write_text(
        "def add_numbers(a: int, b: int) -> int:\n    return a + b\n",
        encoding="utf-8",
    )

    files = [
        _StubFile(path="src/auth.py", language="Python", size_bytes=auth_file.stat().st_size),
        _StubFile(path="src/math_utils.py", language="Python", size_bytes=math_file.stat().st_size),
    ]
    chunks = chunk_repository_files(
        repo_root=tmp_path,
        indexed_files=files,
        symbols_by_file={"src/auth.py": [("verify_jwt_token", 2, 3)]},
    )
    assert len(chunks) >= 2
    assert all("super-secret-value-999" not in c.chunk_text for c in chunks)

    candidates = [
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
    assert len(candidates[0]["embedding"]) == EMBEDDING_DIM

    q = "How does verify_jwt_token validate JWT tokens?"
    ranked = rank_chunks_hybrid(
        query=q,
        query_embedding=embed_text_deterministic(q),
        candidates=candidates,
        top_k=2,
    )
    assert ranked[0]["file_path"] == "src/auth.py"
    assert ranked[0]["symbol_name"] == "verify_jwt_token"


def test_multi_provider_rest_adapters_with_mock_transport() -> None:
    seen_headers: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if "generativelanguage" in str(request.url):
            seen_headers.append(("gemini", request.headers.get("x-goog-api-key", "")))
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "answer": "Gemini verified response.",
                                                "citations": [
                                                    {
                                                        "file_path": "src/app.py",
                                                        "start_line": 1,
                                                        "end_line": 3,
                                                    }
                                                ],
                                            }
                                        )
                                    }
                                ]
                            }
                        }
                    ],
                    "usageMetadata": {"promptTokenCount": 42, "candidatesTokenCount": 18},
                },
            )
        if "anthropic" in str(request.url):
            seen_headers.append(("claude", request.headers.get("x-api-key", "")))
            return httpx.Response(
                200,
                json={
                    "content": [
                        {
                            "type": "text",
                            "text": '{"answer":"Claude verified response.","citations":[]}',
                        }
                    ],
                    "usage": {"input_tokens": 30, "output_tokens": 12},
                },
            )
        seen_headers.append(("openai", request.headers.get("authorization", "")))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '{"answer":"OpenAI verified response.","citations":[]}'
                        }
                    }
                ],
                "usage": {"prompt_tokens": 25, "completion_tokens": 10},
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    g_resp = GeminiProvider(api_key="gem-key-123", client=client).generate(
        system_prompt="sys", user_prompt="usr"
    )
    c_resp = ClaudeProvider(api_key="ant-key-456", client=client).generate(
        system_prompt="sys", user_prompt="usr"
    )
    o_resp = OpenAIProvider(api_key="oai-key-789", client=client).generate(
        system_prompt="sys", user_prompt="usr"
    )

    assert g_resp.content == "Gemini verified response."
    assert g_resp.prompt_tokens == 42 and g_resp.completion_tokens == 18
    assert c_resp.content == "Claude verified response."
    assert o_resp.content == "OpenAI verified response."
    assert ("gemini", "gem-key-123") in seen_headers
    assert ("claude", "ant-key-456") in seen_headers
    assert ("openai", "Bearer oai-key-789") in seen_headers


def test_langgraph_copilot_privacy_and_citation_verification() -> None:
    calls = 0

    def fail_if_called(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(500)

    chunks = [
        {
            "file_path": "src/service.py",
            "start_line": 1,
            "end_line": 8,
            "symbol_name": "run_service",
            "snippet": "def run_service():\n    return 'ok'",
            "embedding": embed_text_deterministic("def run_service return ok"),
        }
    ]
    bounds = {"src/service.py": 8}

    # Privacy opt-out blocks egress even when key is present
    local_out = run_copilot_agent(
        CopilotAgentInput(
            question="Explain run_service",
            project_name="Demo",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
            provider_name="GEMINI",
            api_key="secret-key",
            http_client=httpx.Client(transport=httpx.MockTransport(fail_if_called)),
        )
    )
    assert calls == 0
    assert local_out.egress_used is False
    assert local_out.mode == "LOCAL_GROUNDED"
    assert len(local_out.citations) == 1
    assert local_out.citations[0].file_path == "src/service.py"

    with pytest.raises(CopilotPolicyError) as exc_info:
        run_copilot_agent(
            CopilotAgentInput(
                question="Explain run_service",
                project_name="Demo",
                chunks=chunks,
                file_line_bounds=bounds,
                allow_code_egress=False,
                require_external_llm=True,
                provider_name="GEMINI",
                api_key="secret-key",
            )
        )
    assert exc_info.value.code == "AI_EGRESS_DISABLED"

    # External LLM with hallucinated file citation + out-of-bounds line range gets sanitized
    def external_handler(request: httpx.Request) -> httpx.Response:
        body = {
            "answer": "Service runs cleanly.",
            "citations": [
                {"file_path": "fake/nonexistent.py", "start_line": 1, "end_line": 20},
                {"file_path": "src/service.py", "start_line": 1, "end_line": 999},
            ],
        }
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": json.dumps(body)}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 7},
            },
        )

    ext_out = run_copilot_agent(
        CopilotAgentInput(
            question="Explain run_service",
            project_name="Demo",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=True,
            require_external_llm=True,
            provider_name="OPENAI",
            api_key="oai-key",
            http_client=httpx.Client(transport=httpx.MockTransport(external_handler)),
        )
    )
    assert ext_out.egress_used is True
    assert ext_out.mode == "EXTERNAL_LLM"
    assert [c.file_path for c in ext_out.citations] == ["src/service.py"]
    assert ext_out.citations[0].end_line == 8


def test_provider_model_validation_and_transient_retry_recovery() -> None:
    from ai_core.providers import ProviderError

    with pytest.raises(ProviderError) as invalid_exc:
        GeminiProvider(api_key="gem-key", model_name="../v1beta/otherEndpoint?x=1")
    assert invalid_exc.value.code == "AI_INVALID_MODEL"

    attempts = {"count": 0}

    def retry_handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(429, headers={"retry-after": "0"})
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {"answer": "Recovered after 429.", "citations": []}
                                    )
                                }
                            ]
                        }
                    }
                ],
                "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 4},
            },
        )

    provider = GeminiProvider(
        api_key="gem-key",
        model_name="gemini-2.0-flash",
        client=httpx.Client(transport=httpx.MockTransport(retry_handler)),
        max_retries=2,
        backoff_base_seconds=0.0,
    )
    res = provider.generate(system_prompt="sys", user_prompt="usr")
    assert attempts["count"] == 2
    assert res.content == "Recovered after 429."

    def auth_fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "bad key"})

    auth_provider = OpenAIProvider(
        api_key="bad-key",
        client=httpx.Client(transport=httpx.MockTransport(auth_fail_handler)),
        backoff_base_seconds=0.0,
    )
    with pytest.raises(ProviderError) as auth_exc:
        auth_provider.generate(system_prompt="sys", user_prompt="usr")
    assert auth_exc.value.code == "AI_AUTH_ERROR"
