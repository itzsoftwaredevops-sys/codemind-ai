"""CODEMIND AI intelligence core package."""

from ai_core.copilot_agent import (
    Citation,
    CopilotAgentInput,
    CopilotAgentOutput,
    CopilotPolicyError,
    run_copilot_agent,
)
from ai_core.embeddings import (
    EMBEDDING_DIM,
    CodeChunk,
    chunk_repository_files,
    cosine_similarity,
    embed_text_deterministic,
    rank_chunks_hybrid,
)
from ai_core.providers import (
    DEFAULT_MODELS,
    AIProviderName,
    ClaudeProvider,
    GeminiProvider,
    LLMProviderAdapter,
    LLMResponse,
    OpenAIProvider,
    ProviderError,
    build_provider_adapter,
)

__version__ = "0.2.0"

__all__ = [
    "AIProviderName",
    "Citation",
    "ClaudeProvider",
    "CodeChunk",
    "CopilotAgentInput",
    "CopilotAgentOutput",
    "CopilotPolicyError",
    "DEFAULT_MODELS",
    "EMBEDDING_DIM",
    "GeminiProvider",
    "LLMProviderAdapter",
    "LLMResponse",
    "OpenAIProvider",
    "ProviderError",
    "__version__",
    "build_provider_adapter",
    "chunk_repository_files",
    "cosine_similarity",
    "embed_text_deterministic",
    "rank_chunks_hybrid",
    "run_copilot_agent",
]
