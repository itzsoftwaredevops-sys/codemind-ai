# CODEMIND AI — Usability Study Package (`PREPARED, NOT CONDUCTED`)

- **Status:** **`PREPARED, NOT CONDUCTED`** *(0 participants recruited, 0 sessions executed, 0 personal data collected)*
- **Programme:** B.Sc. Software Engineering Final Year Project · Federal University Dutse, Nigeria
- **Owner:** Abdulganiyyu Mustapha Muhammad
- **Prepared Date:** `2027-01-01`
- **Ethics Gate:** Human-subject sessions **MUST NOT** start until written departmental / institutional research ethics review (or documented exemption) and signed informed consent are obtained.

---

## 1. Study Objective & Design

Evaluate whether target software engineering users (undergraduate CS/SE students and junior developers) can accurately inspect, understand, and verify an unfamiliar multi-language repository using CODEMIND AI compared against manual source browsing alone (recommended: within-subjects counterbalanced design using two comparable small open-source repositories, Order A->B vs B->A).

## 2. Recruitment Criteria

- **Target Sample:** `n = 12–16` consenting volunteers (minimum `10` for basic descriptive medians/IQR and Wilson CI assumptions).
- **Inclusion Criteria:**
  - Aged `18+` years.
  - Prior coursework or practical familiarity with at least one of Python, JavaScript, or TypeScript.
  - Willing and able to complete a `45–60` minute supervised or recorded task session.
- **Exclusion Criteria:**
  - Direct author or contributor to CODEMIND AI source code.
  - Unavailability of informed consent before session start.

## 3. Participant Information & Informed Consent Draft

> **Draft Notice — For Institutional Review Only (Do Not Distribute Before Approval)**
>
> **Study Title:** Evaluating Repository Understanding and Source-Grounded Analysis Using CODEMIND AI
> **Purpose:** This academic study investigates how effectively software engineers navigate architecture, dependencies, security findings, and source citations in an unfamiliar codebase.
> **What You Will Do:** Complete 5 structured code-comprehension tasks (`~35 min`) using a local isolated CODEMIND AI instance (and/or raw source viewer), followed by a brief anonymous usability questionnaire (`~10 min`).
> **Risks & Privacy:** No private personal repositories or credentials are used. No audio/video recordings are stored unless you separately opt in. Participation is strictly voluntary; you may pause or withdraw at any time before anonymization without academic or personal penalty.
> **Contact:** Abdulganiyyu Mustapha Muhammad, Department of Software Engineering, Federal University Dutse *(supervisor contact inserted upon departmental approval)*.
>
> `[ ]` I confirm I am 18+ and have read and understood this sheet.
> `[ ]` I voluntarily consent to participate using anonymized task records.
> Participant Code (assigned separately from identity): `P-___` · Date: `YYYY-MM-DD`

## 4. Standardized Task Protocol (`5` Tasks, `35 min` Total)

All participants use the same pinned repository snapshot(s) in an isolated local workspace (`EMAIL_TRANSPORT=disabled`, `LOCAL_EXTRACTIVE` mode unless external LLM is separately approved):

| Task | Prompt Given to Participant | Target Surface | Time Cap |
| :---: | :--- | :--- | :---: |
| `T1` | Identify the entry-point HTTP routes and which service module handles each route. | Architecture & API Intelligence | `6 min` |
| `T2` | Locate any circular dependency or unused declared dependency in the repository. | Dependencies Graph | `6 min` |
| `T3` | Distinguish declared foreign-key constraints from heuristically inferred database relationships. | Database ER Diagram | `6 min` |
| `T4` | Triage one seeded security finding and determine whether the second subprocess call is safe. | Security Findings + Explorer | `8 min` |
| `T5` | Ask the Copilot one answerable question and one unanswerable question; verify cited lines against raw source. | Copilot + Explorer | `9 min` |

## 5. Task Success Definitions

Each task is scored independently on three observable measures:
- **Binary Completion:** `1` = correct answer supported by cited file/line within time cap; `0` = incorrect, incomplete, or timed out.
- **Time on Task:** Seconds from task start prompt to participant submission.
- **Evidence Verification Accuracy:** Did participant verify raw source code before accepting a heuristic/inferred claim or abstention? (`1` = yes, `0` = accepted unverified).

## 6. Post-Session Usability Questionnaire

1. **System Usability Scale (SUS — 10 standard 5-point Likert items, 1 = Strongly Disagree to 5 = Strongly Agree):** Computed strictly per Brooke (1996) formula (`0–100` scale).
2. **CODEMIND-Specific Transparency Items (5-point Likert):**
   - `Q11`: The distinction between measured facts, heuristic estimates, and `LOCAL_EXTRACTIVE` summaries was clear.
   - `Q12`: Source citations led directly to the lines needed to verify claims.
   - `Q13`: When scanners were unavailable (`TOOL_UNAVAILABLE`), the UI clearly prevented assuming the repository was clean.
   - `Q14`: Recommended refactoring or testing cards were specific and actionable (free-text follow-up).
3. **Open Feedback:** Most confusing element; single most valuable improvement.

## 7. Data Minimization Plan

- Collect **only**: assigned random participant code (`P-01..P-16`), self-reported experience bucket (`<1 yr`, `1–2 yrs`, `>2 yrs`), task correctness (`0`/`1`), task duration (`s`), SUS/Likert integers, and redacted free-text comments.
- Do **NOT** collect: full names in dataset CSVs, matriculation numbers, email addresses, IP addresses, device fingerprints, raw browser cookies, or personal source code.

## 8. Anonymization & Retention Plan

- Signed consent forms (if paper/PDF) are stored **physically/logically separated** from research CSVs under supervisor control and destroyed after the retention period mandated by Federal University Dutse.
- Research CSVs use random non-sequential participant codes (`P-XX`) mapped nowhere in the public Git repository.
- Free-text responses are manually screened to strip any accidental identifying remarks before analysis or thesis appendix inclusion.

## 9. Statistical Analysis Approach

- Report **descriptive statistics** (counts, percentages, medians, IQR, min–max) for `T1–T5` completion, time on task, and SUS scores — avoiding overclaiming statistical significance on small samples (`n < 20`).
- If paired comparison (CODEMIND AI vs manual baseline) is executed with `n >= 10`, use non-parametric **Wilcoxon signed-rank test** for continuous time/SUS and **McNemar's test** for binary task success, disclosing exact p-values, effect sizes, and multiple-comparison adjustments (Holm-Bonferroni).
- Report dropouts, partial completions, and technical hiccups verbatim.

## 10. Institutional Approval Checklist (Complete Before Recruiting)

- [ ] Faculty/Departmental supervisor review & signature on study protocol.
- [ ] Research ethics approval or written exemption determination from Federal University Dutse.
- [ ] Finalized Participant Information Sheet & Consent Form with supervisor contact.
- [ ] Isolated, resettable local evaluation environment verified (`0` external code egress).
- [ ] Dry-run pilot with supervisor (excluded from final participant counts).
- [ ] Participant recruitment notice approved.
- [ ] Data storage & deletion timeline documented.
