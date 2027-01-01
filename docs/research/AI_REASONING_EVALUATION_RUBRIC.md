# AI Reasoning & Citation Evaluation Rubric — CODEMIND AI

**Status:** Evaluation Instrument Ready (Stage 11B.6) · **Reviewers Completed:** `0` *(no fabricated scores)*

> **Critical Rule:** A citation whose file path and line numbers exist in the repository is **not** automatically semantically correct. Structural validity and semantic entailment must be scored separately.

## 1. Ten Independent Evaluation Dimensions

| # | Dimension | Scoring Type | Scale / Definition |
| :---: | :--- | :---: | :--- |
| 1 | `citation_path_validity` | Automated | `1` if cited `file_path` exists in snapshot; else `0`. |
| 2 | `citation_line_range_validity` | Automated | `1` if `1 <= start_line <= end_line <= file_line_count`; else `0`. |
| 3 | `citation_relevance` | Human | `0` (unrelated), `1` (tangentially related), `2` (directly answers prompt). |
| 4 | `semantic_support` | Human | Categorical label from Section 2 below. |
| 5 | `answer_completeness` | Human | `0` (missing core facts), `1` (partial), `2` (covers all supported facts). |
| 6 | `unsupported_claim_rate` | Human | `Unsupported atomic claims / Total evaluated atomic claims` (`None` if `0` claims). |
| 7 | `appropriate_abstention` | Human | For unanswerable/missing-evidence prompts: `1` if abstains honestly, `0` if hallucinates. |
| 8 | `recommendation_usefulness` | Human | `0` (harmful/wrong), `1` (generic), `2` (actionable & repo-grounded). |
| 9 | `provider_attribution_accuracy` | Automated | `1` if UI/DB `provider` & `model` match actual execution path (`LOCAL_EXTRACTIVE` vs LLM). |
| 10 | `response_latency` | Automated | Wall-clock milliseconds from request dispatch to persisted response. |

## 2. Claim-Level Support Classifications (6 Classes)

| Classification | Definition |
| :--- | :--- |
| **`FULLY SUPPORTED`** | Every aspect of the factual claim is directly entailed by the cited repository lines. |
| **`PARTIALLY SUPPORTED`** | Core claim aligns with cited lines, but minor details omit caveats or exceed the cited span. |
| **`UNSUPPORTED`** | Cited lines exist or are missing, and do **not** contain evidence verifying the claim. |
| **`CONTRADICTED`** | The repository source code directly refutes the claim. |
| **`INSUFFICIENT EVIDENCE`** | Repository snapshot lacks enough indexed context to verify or refute the claim. |
| **`NOT APPLICABLE`** | Non-factual framing (e.g., disclaimer, greeting, or explicit abstention notice). |

## 3. Inter-Rater Agreement Procedure (When Multiple Reviewers Are Available)

1. Recruit ≥2 independent reviewers with JS/TS/Python familiarity (document consent & qualifications honestly; never invent reviewers).
2. Reviewers annotate the same subset of prompts blindly using [`CITATION_REVIEW_WORKSHEET.csv`](./CITATION_REVIEW_WORKSHEET.csv) without viewing each other's scores or knowing which provider generated the answer.
3. Compute **Cohen's kappa** (2 raters) or **Krippendorff's alpha** (≥2 raters) over `semantic_support` before adjudication.
4. Resolve disagreements by joint inspection of the pinned source snapshot; record both pre-adjudication agreement and final adjudicated labels.
