# AI Provider Verification Report (`EXT-4`) — Stage 11B.5

- **Date:** 2026-12-31
- **Expenditure:** **₦0** · **External Paid or Free Live LLM Calls Executed:** **`0`** *(no API keys configured in local env)*
- **Opt-In Bounded Live Harness:** [`scripts/verify_live_ai_provider.py`](../../scripts/verify_live_ai_provider.py) (`max_retries=0`, max `2` approved prompts against `tests/fixtures/public_sample_repo`, secret pre-check, requires `--confirm-zero-cost` and explicit `--model <id>`).

## 1. Per-Provider Independent Verification Status

| Provider | Model Adapter | Contract / Mock Tests | Live API Verification | Official Free-Tier / Pricing Terms (2026) |
| :--- | :--- | :---: | :---: | :--- |
| **`LOCAL_EXTRACTIVE`** | `codemind-grounded-rag-v1` (deterministic hybrid RAG) | **LOCAL VERIFIED** | **N/A (No Egress)** | Always free, zero external network access. |
| **Google Gemini** | `GeminiProvider` (`v1beta/models/{model}:generateContent`) | **MOCK VERIFIED** | **BLOCKED** (`GEMINI_API_KEY` absent) | **Free Tier available** via Google AI Studio (`ai.google.dev/pricing`) on eligible flash/flash-lite models with RPM/TPM/RPD caps (resets midnight PT). **Important:** Free-tier prompts/responses may be used by Google to improve services — send approved public sample code only. |
| **Anthropic Claude** | `ClaudeProvider` (`api.anthropic.com/v1/messages`) | **MOCK VERIFIED** | **BLOCKED** (`ANTHROPIC_API_KEY` absent) | Pay-as-you-go MTok billing (`platform.claude.com/docs/pricing`). Consumer Claude subscriptions do **not** include API credits. |
| **OpenAI** | `OpenAIProvider` (`api.openai.com/v1/chat/completions`) | **MOCK VERIFIED** | **BLOCKED** (`OPENAI_API_KEY` absent) | Pay-as-you-go MTok billing (`developers.openai.com/api/docs/pricing`). Consumer ChatGPT subscriptions do **not** include API credits. |

> **Governance Rule:** A verified Gemini call must never mark Claude or OpenAI as verified. `LOCAL_EXTRACTIVE` fallback responses are never represented as external LLM reasoning.

## 2. Hardening Repairs Applied in Stage 11B.5

1. **`max_retries` Propagation (`providers.py`, `copilot_agent.py`):** Added `max_retries: int = 2` to `build_provider_adapter(...)` and `CopilotAgentInput` so bounded live verification executes with `max_retries=0` (strictly 1 HTTP call per prompt).
2. **Honest Copilot Provider Badge (`apps/web/src/app/analysis/[runId]/copilot/page.tsx`):** Banner badge now computes `externalReady = allow_code_egress && has_api_key && is_enabled`, displaying `LOCAL_EXTRACTIVE` whenever external egress is not actually usable. Each `ASSISTANT` message displays an explicit **`Local Grounded`** vs **`External LLM`** badge alongside `provider · model`.

## 3. Deterministic Contract Verification Evidence

Added [`tests/unit/test_ai_provider_contracts.py`](../../tests/unit/test_ai_provider_contracts.py) verifying:
- `GeminiProvider`, `ClaudeProvider`, and `OpenAIProvider` response & fenced-JSON parsing plus token telemetry (`prompt_tokens`, `completion_tokens`, `egress_used=True`).
- Error mapping: `AI_INVALID_MODEL` allowlist, `AI_RATE_LIMITED` (`429`), `AI_AUTH_ERROR` (`401`), `AI_PROVIDER_UNREACHABLE` (timeout), `AI_PROVIDER_ERROR` (invalid JSON).
- `max_retries=0` sends strictly `1` outbound request on HTTP `429`.
- `LOCAL_EXTRACTIVE` fallback when key missing, `require_external_llm=True` failing closed (`403 AI_EGRESS_DISABLED`), prompt-injection fencing (`<untrusted_repository_context>`), hallucinated file citation stripping, and line-range clamping.

## 4. Exact Owner Actions to Unblock `EXT-4` (Zero-Cost Path)

1. Confirm a **zero-charge** Google AI Studio Gemini Free Tier key (no billing account attached).
2. Check current free-tier eligible model ID at `https://ai.google.dev/pricing`.
3. Set `GEMINI_API_KEY` solely in your local shell environment (never commit, never paste in chat) and run:
   ```powershell
   .\.venv\Scripts\python.exe scripts/verify_live_ai_provider.py --provider GEMINI --model <free-tier-model-id> --confirm-zero-cost
   ```
   *(Claude & OpenAI remain `BLOCKED` unless separate API budget is authorized.)*
