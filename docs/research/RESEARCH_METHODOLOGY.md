# Academic Research Methodology — CODEMIND AI

**Proposed Research Title:**  
*"Design and Implementation of an AI-Driven Software Repository Intelligence System for Automated Legacy Software Analysis, Architectural Understanding, and Modernization."*

**Degree Context:** B.Sc. Software Engineering Final Year Project

---

## 1. Research Objectives

1. Design and implement an automated, security-hardened software repository ingestion and indexing system.
2. Engineer a deterministic static extraction pipeline for architectural components, module dependencies, APIs, and database schemas across JavaScript, TypeScript, and Python repositories.
3. Integrate normalized static security scanning (Semgrep) and dependency vulnerability analysis (OSV-Scanner) with technical debt prioritization.
4. Build a repository-aware AI Copilot using Retrieval-Augmented Generation (RAG) and LangGraph constrained by deterministic evidence and file/line citations.
5. Empirically evaluate the platform's extraction accuracy, detection effectiveness, AI grounding quality, and runtime performance.

## 2. Research Questions

- **RQ1 (Architecture Extraction):** How effectively can the platform extract architectural relationships from supported repositories?
- **RQ2 (Security & Quality Detection):** How accurately can the analysis pipeline identify selected security and code-quality issues?
- **RQ3 (AI Explanation Grounding):** How effectively can repository-aware AI explain unfamiliar software systems with verifiable file/line evidence?
- **RQ4 (Engineering Utility):** How useful are the platform's engineering recommendations to developers?

## 3. Evaluation Methodology (Executed in Phase 9)

- **RQ1 Evaluation:** Construct a ground-truth benchmark suite (`tests/benchmarks/`) of labeled JS, TS, and Python repositories with manually verified module/import/route/DB edge sets. Compute **Precision**, **Recall**, and **F1-score** of extracted `architecture_edges`, `api_endpoints`, and `database_relationships`.
- **RQ2 Evaluation:** Use controlled vulnerable fixture repositories (seeded CWE patterns and known vulnerable lockfile dependencies) to measure True Positives, False Positives, False Negatives, Precision, and Recall without fabricating scores.
- **RQ3 Evaluation:** Structured prompt suite across benchmark repositories measuring **Citation Validity Rate** (do cited files/lines exist and support the claim?), **Hallucination Rate**, and **Abstention Accuracy** when evidence is missing.
- **RQ4 & Performance Evaluation:** Record reproducible execution latency, memory usage, and developer evaluation rubric scores (documented with exact hardware/software specs in `docs/research/evidence/`).

## 4. Academic Integrity Rule

- Never fabricate literature citations, experimental metrics, or survey results.
- Literature review references and empirical measurements will be added only as they are verified and executed.
- All implementation evidence is separated from unverified hypotheses in `CODEMIND_RESEARCH_LOG.md`.
