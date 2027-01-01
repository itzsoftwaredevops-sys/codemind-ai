# Stage 11B.9 — Residual `KI-015` Defect Remediation Report (`B4`)

- **Date:** `2027-01-01` · **Branch:** `feat/stage-11b9-reliability-consolidation`
- **Frozen `B4` Manifest:** [`B4_CONFIGURATION_MANIFEST.json`](./B4_CONFIGURATION_MANIFEST.json) (`1fb5aa83953a0b982fe6f9ff2da5b4255c4af527e7381cfd20689bec3550db99`)
- **Frozen Source SHA-256s:**
  - `packages/ai-core/src/ai_core/embeddings.py`: `ea251d216c0a5109941c3af446469371be256557c73685d94e93272644e80a34`
  - `packages/ai-core/src/ai_core/copilot_agent.py`: `50f8ff22ff635fa73bc771e10714da0f2e256ad58359b3c7d85502cf6fdd3f62`
  - `packages/language-adapters/src/language_adapters/python_adapter.py`: `6eeab5096e4fcf65853086502625a0d0a11f0246fbaebe5612189be88a1372e9`

---

## 1. Fixes Implemented (Generalized, No Overfitting to Prompts)

1. **`C1` — Entity-Anchored False-Premise Detection (`S8-EB-08` Class):**
   - `extract_query_profile` (`embeddings.py`) builds **`concept_groups`** (one concept per raw non-stop/non-repo-meta word so splitting `EventsController` into 3 subtokens cannot inflate coverage) and flags mid-sentence proper nouns, acronyms, and code identifiers (`is_technical`).
   - `_local_grounded_node` (`copilot_agent.py`) computes repo-wide concept coverage across **all authorized chunks**. When `query_intent == "CODE_BEHAVIOR"`, `total_concepts >= 3`, `matched == 1`, `unmatched >= 2`, `unmatched_technical >= 1`, and `coverage <= 0.34`, `B4` returns **`evidence_state = "INSUFFICIENT_EVIDENCE"`**, **`0` citations**, explicitly naming the existing entity and the unsupported premise terms. When `>=1` concepts match alongside missing technical terms, `B4` returns **`PARTIAL_EVIDENCE`**.
2. **`C2` — Python Decorator & Module-Level Context (`S8-SP-05` Class):**
   - Added `_expand_python_decorator_spans` (`embeddings.py`) using stdlib `ast.parse` (with `SyntaxError` fallback). Expands Python function/async-function/class/method spans upward to include contiguous `decorator_list[0].lineno` (single, stacked, multiline, Flask/FastAPI/Blueprint/method decorators) without pulling in unrelated preceding statements. Emits compact module-level preamble chunks for uncovered top-level statements (`sensor_bp = Blueprint(...)`, routers, exports).
3. **`C3` — Grounded Repository Metadata & Listing Intent (`S8-TS-05` Class):**
   - Added `query_intent` (`"REPO_METADATA"` vs `"CODE_BEHAVIOR"`) in `embeddings.py` and `_build_metadata_response` in `copilot_agent.py`. Metadata answers use strictly authorized run metadata (`file_line_bounds`, `structural_context["languages"]`), distinguish themselves clearly as **Metadata-Based Repository Summary (not code-behavior inference)**, and emit up to `4` bounded structural citations.
4. **Explicit Provider Attribution & States:**
   - Added `evidence_state` and `query_intent` fields (backward-compatible defaults) on `CopilotAgentOutput`. Preserved `LOCAL_EXTRACTIVE` attribution (`egress_used=False`, `0` external LLM calls) and zero arbitrary confidence scores.

## 2. Diagnostic Verification on Consumed `S8` (NOT Untouched Confirmation)

| Diagnostic Case | `B2` (Stage 11B.8) | `B4` (Stage 11B.9) |
| :--- | :--- | :--- |
| `S8-EB-08` (entity-anchored false premise) | `FN` (`0.3883`, answered) | **`INSUFFICIENT_EVIDENCE`, `0` citations** |
| `S8-SP-05` (Flask Blueprint decorators) | `FP` (abstained, `0.0668`) | **`SUFFICIENT_EVIDENCE`, `3` citations** |
| `S8-TS-05` (repo file listing) | `FP` (abstained, `0.0`) | **`SUFFICIENT_EVIDENCE` (`REPO_METADATA`), `3` citations** |
| Consumed `S8` overall (`60` prompts) | `19/2/1/38` (`F1=0.9268`) | **`20/0/0/40` (`F1=1.0000`)** |

*Unit tests:* `tests/unit/test_stage11b9_copilot_b4.py` (`4/4` passed) + `tests/unit/test_stage11b8_copilot_reliability.py` (`4/4` passed). Untouched confirmation appears separately in [`STAGE_11B_9_COMPARATIVE_RESULTS.md`](./STAGE_11B_9_COMPARATIVE_RESULTS.md).
