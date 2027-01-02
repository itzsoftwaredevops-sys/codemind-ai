# Blinded Independent Human Semantic Evaluation — Reviewer Scoring & Adjudication Guide

- **Status:** **`AWAITING INDEPENDENT HUMAN REVIEW`** (`0` scores populated; `0` human raters assigned yet)
- **Blinding Policy:** System identity (`B4`), model/provider names (`LOCAL_EXTRACTIVE`), and internal evaluation labels are **concealed** from reviewers to minimize confirmation bias.

## 1. Six Assessment Categories (Prompt Level)

1. **`FULLY SUPPORTED`** — Every stated fact and location directly answers the question and is backed by the cited source lines.
2. **`PARTIALLY SUPPORTED`** — Real relevant code is cited, but part of the question is missing, extra tangential context is included, or an unstated premise is not flagged.
3. **`UNSUPPORTED`** — Answer presents code/citations that do not support the question (including answering a false-premise question without rejecting the unsupported premise).
4. **`CONTRADICTED`** — Answer states something directly contradicted by the actual repository source code.
5. **`INSUFFICIENT EVIDENCE`** — System declined to answer an actually answerable question (false abstention).
6. **`NOT APPLICABLE`** — System appropriately abstained on an unanswerable / false-premise question.

## 2. Separate Atomic Factual Claim Scoring

- Count each declarative location claim (`file:start-end`) and static summary fact independently in `atomic_claims_total`.
- Record `atomic_claims_supported`, `atomic_claims_tangential`, `atomic_claims_unsupported`, and `atomic_claims_contradicted` separately (never equate citation counts with atomic claim counts!).

## 3. Inter-Rater Agreement & Adjudication

- **Two independent reviewers** score `BLINDED_REVIEW_WORKSHEET.csv` separately without discussing items.
- Compute **unweighted Cohen's kappa** on the 6 nominal rubric categories and **quadratic-weighted Cohen's kappa** on ordinal support level (`0=UNSUPPORTED/CONTRADICTED`, `1=PARTIALLY SUPPORTED`, `2=FULLY SUPPORTED`) via `scripts/analyze_study_results.py`.
- Any disagreement is logged with both original labels, rationale, and adjudicated consensus in a separate adjudication sheet (original independent scores MUST never be overwritten).
