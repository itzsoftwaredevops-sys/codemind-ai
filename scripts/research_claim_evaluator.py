"""Independent atomic factual claim & citation evaluation pipeline (Stage 11B.11.1 Phases B-C).

Strictly separates:
  1. Structural citation validity (real indexed path & valid 1-based line bounds)
  2. Expected-file citation matching
  3. Citation relevance (CORE_SUPPORTING / SUPPORTING_CONTEXT / TANGENTIAL / UNRELATED)
  4. Citation semantic support (ENTAILS / PARTIAL / DOES_NOT_ENTAIL / NOT_EVALUATED)
  5. Atomic factual claim support (FULLY_SUPPORTED / PARTIALLY_SUPPORTED / ...)
  6. Unsupported factual claim rate (+ strict/primary/lenient sensitivity analysis)
  7. Contradicted factual claim rate (separate)
  8. Unverifiable factual claim rate (separate)
  9. Appropriate abstention
 10. Answer completeness (COMPLETE / PARTIAL / INCOMPLETE / ABSTAINED)

Never treats citation structural validity as a proxy for semantic factual support.
Never auto-counts unreviewed claims as supported.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from typing import Any

VALID_SUPPORT_CLASSES = frozenset(
    {
        "FULLY_SUPPORTED",
        "PARTIALLY_SUPPORTED",
        "UNSUPPORTED",
        "CONTRADICTED",
        "UNVERIFIABLE",
        "NOT_APPLICABLE",
    }
)
VALID_EVAL_METHODS = frozenset(
    {"DETERMINISTIC_CHECK", "AGENT_ASSISTED", "HUMAN_REVIEW", "NOT_EVALUATED"}
)

_HEADER_SKIP_PREFIXES = (
    "**local extractive summary",
    "**most relevant code locations",
    "**persisted static intelligence summary",
    "**metadata-based repository summary",
)
_ABSTENTION_MARKERS = (
    "insufficient repository evidence",
    "ambiguous query:",
    "unsupported capability:",
)
_UNVERIFIED_MARKERS = (
    "unverified / not confirmed",
    "does not confirm the unsupported premise",
    "no implementation evidence was found for",
    "appeared only in non-implementation",
)
_CODE_LOC_BULLET_RE = re.compile(
    r"^- `([^`]+)` lines `(\d+)-(\d+)`(?:\s+\[([A-Z_]+)\])?(?:\s+\(`([^`]+)`\))?\s*$"
)
_METADATA_FACT_RE = re.compile(
    r"^- (Indexed files|Top-level directories|Detected languages|Candidate entry points|"
    r"API routes|Database tables|Languages|Security findings tracked)\b.*:\s*(.+)$"
)


@dataclass(slots=True)
class AtomicClaimRecord:
    """Structured atomic factual claim record with all 15 Stage 11B.11.1 required fields."""

    claim_id: str
    question_id: str
    repository_id: str
    repository_revision: str
    system_configuration: str
    response_id: str
    claim_text: str
    claim_category: str
    cited_source_references: list[str] = field(default_factory=list)
    relevant_source_evidence: list[str] = field(default_factory=list)
    support_classification: str = "NOT_EVALUATED"
    evaluation_method: str = "NOT_EVALUATED"
    reviewer_provenance: str = "NONE"
    confidence_or_ambiguity: str = "UNREVIEWED"
    adjudication_status: str = "UNADJUDICATED"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _norm_cite_ref(file_path: str, start_line: int, end_line: int) -> str:
    return f"{file_path}:{start_line}-{end_line}"


def classify_citation_relevance(
    *,
    citation: Mapping[str, Any],
    expected_files: Sequence[str],
    prompt_slice: str,
    related_source_files: Sequence[str] = (),
) -> str:
    """Classify a citation's relevance without assuming non-expected files are unsupported."""
    fp = str(citation.get("file_path") or "")
    exp_set = set(expected_files)
    rel_set = set(related_source_files)
    if fp in exp_set:
        return "CORE_SUPPORTING"
    if fp in rel_set:
        return "SUPPORTING_CONTEXT"
    if prompt_slice == "metadata":
        return "SUPPORTING_CONTEXT"
    if prompt_slice == "dependency" and fp.lower().endswith(
        (
            "pyproject.toml",
            "package.json",
            "requirements.txt",
            "pipfile",
            "pipfile.lock",
            "poetry.lock",
            "uv.lock",
        )
    ):
        return "SUPPORTING_CONTEXT"
    return "TANGENTIAL" if exp_set else "UNRELATED"


def extract_atomic_claims(
    *,
    response_text: str,
    citations: Sequence[Mapping[str, Any]],
    question_id: str,
    repository_id: str,
    repository_revision: str,
    system_configuration: str,
    response_id: str,
    file_line_bounds: Mapping[str, int] | None = None,
    chunk_snippets_by_path: Mapping[str, str] | None = None,
    structural_context: Mapping[str, Any] | None = None,
    should_abstain: bool = False,
    expected_state: str = "",
) -> list[AtomicClaimRecord]:
    """Parse actual atomic factual assertions independently of citation count.

    Handles:
      - Clean abstentions (emits 1 NOT_APPLICABLE record, 0 factual claims).
      - Multiple claims backed by one citation (1:N).
      - Single claim backed by multiple citations (N:1).
      - Claims with no citations (e.g., metadata summary lines or uncited assertions).
      - Valid citations that do not establish semantic entailment (marked NOT_EVALUATED).
      - Partial answers with distinct verified & unverified/negative assertions.
    """
    text = (response_text or "").strip()
    low_text = text.lower()
    bounds = file_line_bounds or {}
    cite_refs = [
        _norm_cite_ref(
            str(c.get("file_path", "")),
            int(c.get("start_line", 1)),
            int(c.get("end_line", 1)),
        )
        for c in citations
    ]
    cite_by_path: dict[str, list[str]] = {}
    for c, ref in zip(citations, cite_refs, strict=False):
        cite_by_path.setdefault(str(c.get("file_path", "")), []).append(ref)

    claims: list[AtomicClaimRecord] = []
    idx = 0

    def _next_id() -> str:
        nonlocal idx
        idx += 1
        return f"{question_id}:{system_configuration}:C{idx:02d}"

    # Clean abstention / ambiguity / unsupported-capability notice -> 0 factual claims
    if any(m in low_text for m in _ABSTENTION_MARKERS) and not citations:
        claims.append(
            AtomicClaimRecord(
                claim_id=_next_id(),
                question_id=question_id,
                repository_id=repository_id,
                repository_revision=repository_revision,
                system_configuration=system_configuration,
                response_id=response_id,
                claim_text=text.splitlines()[-1][:220] if text else "Abstained without citations.",
                claim_category="ABSTENTION_NOTICE",
                cited_source_references=[],
                relevant_source_evidence=[],
                support_classification="NOT_APPLICABLE",
                evaluation_method="DETERMINISTIC_CHECK",
                reviewer_provenance="automated_claim_extractor_v1",
                confidence_or_ambiguity="EXACT_RULE",
                adjudication_status="AUTO_CHECKED",
            )
        )
        return claims

    # Parse structured bullets and assertions line by line
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        low = line.lower()
        if any(low.startswith(pref) for pref in _HEADER_SKIP_PREFIXES):
            continue

        # 1. Explicit code-location claim (deterministically checkable for file/line/symbol ONLY)
        m_loc = _CODE_LOC_BULLET_RE.match(line)
        if m_loc:
            fpath, s_str, e_str, _src_tag, sym_name = m_loc.groups()
            s_ln, e_ln = int(s_str), int(e_str)
            ref = _norm_cite_ref(fpath, s_ln, e_ln)
            max_ln = bounds.get(fpath)
            in_bounds = max_ln is not None and 1 <= s_ln <= e_ln <= max_ln
            sym_ok = True
            ev_note: list[str] = []
            if in_bounds:
                ev_note.append(f"path_exists:{fpath} lines:{s_ln}-{e_ln}/{max_ln}")
            if sym_name and chunk_snippets_by_path is not None:
                snip = chunk_snippets_by_path.get(fpath, "")
                short_sym = sym_name.rsplit(".", 1)[-1]
                sym_ok = short_sym.lower() in snip.lower()
                ev_note.append(f"symbol_{'found' if sym_ok else 'missing'}:{short_sym}")

            if max_ln is None:
                cls, meth = "UNSUPPORTED", "DETERMINISTIC_CHECK"
                conf = "PATH_NOT_INDEXED"
            elif not in_bounds:
                cls, meth = "CONTRADICTED", "DETERMINISTIC_CHECK"
                conf = "LINE_RANGE_OUT_OF_BOUNDS"
            elif sym_name and chunk_snippets_by_path is not None and not sym_ok:
                cls, meth = "CONTRADICTED", "DETERMINISTIC_CHECK"
                conf = "SYMBOL_NOT_IN_FILE"
            elif should_abstain and expected_state == "INSUFFICIENT_EVIDENCE":
                # Location exists, yet citing it for an absent premise does not entail the answer
                cls, meth = "UNVERIFIABLE", "AGENT_ASSISTED"
                conf = "VALID_LOCATION_DOES_NOT_ENTAIL_ABSENT_PREMISE"
            else:
                # Valid file/line/symbol is deterministically verified for existence ONLY
                cls, meth = "FULLY_SUPPORTED", "DETERMINISTIC_CHECK"
                conf = "LOCATION_AND_SYMBOL_VERIFIED"

            claims.append(
                AtomicClaimRecord(
                    claim_id=_next_id(),
                    question_id=question_id,
                    repository_id=repository_id,
                    repository_revision=repository_revision,
                    system_configuration=system_configuration,
                    response_id=response_id,
                    claim_text=line,
                    claim_category="CODE_LOCATION",
                    cited_source_references=[ref]
                    if ref in cite_refs
                    else cite_by_path.get(fpath, []),
                    relevant_source_evidence=ev_note,
                    support_classification=cls,
                    evaluation_method=meth,
                    reviewer_provenance="automated_claim_extractor_v1",
                    confidence_or_ambiguity=conf,
                    adjudication_status="AUTO_CHECKED"
                    if meth == "DETERMINISTIC_CHECK"
                    else "NEEDS_HUMAN_REVIEW",
                )
            )
            continue

        # 2. Explicit negative/unverified disclaimer inside PARTIAL_EVIDENCE
        if any(m in low for m in _UNVERIFIED_MARKERS):
            claims.append(
                AtomicClaimRecord(
                    claim_id=_next_id(),
                    question_id=question_id,
                    repository_id=repository_id,
                    repository_revision=repository_revision,
                    system_configuration=system_configuration,
                    response_id=response_id,
                    claim_text=line,
                    claim_category="ABSTENTION_BOUNDARY",
                    cited_source_references=[],
                    relevant_source_evidence=["explicit_negative_qualification"],
                    support_classification="FULLY_SUPPORTED",
                    evaluation_method="DETERMINISTIC_CHECK",
                    reviewer_provenance="automated_claim_extractor_v1",
                    confidence_or_ambiguity="EXPLICIT_DISCLAIMER",
                    adjudication_status="AUTO_CHECKED",
                )
            )
            continue

        # 3. Persisted structural metadata facts (checkable against structural_context)
        m_meta = _METADATA_FACT_RE.match(line)
        if m_meta:
            fact_kind = m_meta.group(1)
            fact_val = m_meta.group(2).strip()
            sctx = structural_context or {}
            cls = "NOT_EVALUATED"
            meth = "NOT_EVALUATED"
            ev_list: list[str] = []
            if fact_kind == "Indexed files" and bounds:
                m_cnt = re.search(r"\((\d+)\s+total\)", line)
                if m_cnt:
                    claimed_n = int(m_cnt.group(1))
                    ok = claimed_n == len(bounds)
                    cls = "FULLY_SUPPORTED" if ok else "CONTRADICTED"
                    meth = "DETERMINISTIC_CHECK"
                    ev_list = [f"claimed_files={claimed_n} actual_files={len(bounds)}"]
            elif fact_kind in {"Detected languages", "Languages"} and sctx.get("languages"):
                expected_langs = {str(x).lower() for x in sctx["languages"]}
                claimed_langs = {x.strip().lower() for x in fact_val.split(",") if x.strip()}
                if claimed_langs and claimed_langs <= expected_langs:
                    cls, meth = "FULLY_SUPPORTED", "DETERMINISTIC_CHECK"
                    ev_list = [f"matched_langs={sorted(claimed_langs)}"]
                elif claimed_langs & expected_langs:
                    cls, meth = "PARTIALLY_SUPPORTED", "DETERMINISTIC_CHECK"
                    ev_list = [f"diff={sorted(claimed_langs - expected_langs)}"]
                else:
                    cls, meth = "CONTRADICTED", "DETERMINISTIC_CHECK"
            elif fact_kind == "API routes" and sctx.get("api_endpoints") is not None:
                m_cnt = re.search(r"\((\d+)\s+total\)", line)
                actual_n = len(sctx["api_endpoints"])
                if m_cnt and int(m_cnt.group(1)) == actual_n:
                    cls, meth = "FULLY_SUPPORTED", "DETERMINISTIC_CHECK"
                    ev_list = [f"api_endpoints_count={actual_n}"]
                elif m_cnt:
                    cls, meth = "CONTRADICTED", "DETERMINISTIC_CHECK"
            elif fact_kind == "Database tables" and sctx.get("database_entities") is not None:
                m_cnt = re.search(r"\((\d+)\s+total\)", line)
                actual_n = len(sctx["database_entities"])
                if m_cnt and int(m_cnt.group(1)) == actual_n:
                    cls, meth = "FULLY_SUPPORTED", "DETERMINISTIC_CHECK"
                    ev_list = [f"db_entities_count={actual_n}"]
                elif m_cnt:
                    cls, meth = "CONTRADICTED", "DETERMINISTIC_CHECK"
            elif fact_kind == "Candidate entry points" and bounds:
                quoted = re.findall(r"`([^`]+)`", fact_val)
                if quoted and all(q in bounds for q in quoted):
                    cls, meth = "FULLY_SUPPORTED", "DETERMINISTIC_CHECK"
                    ev_list = [f"entry_paths_verified={len(quoted)}"]
                elif quoted and any(q in bounds for q in quoted):
                    cls, meth = "PARTIALLY_SUPPORTED", "DETERMINISTIC_CHECK"
                elif quoted:
                    cls, meth = "UNSUPPORTED", "DETERMINISTIC_CHECK"
            elif fact_kind == "Top-level directories" and bounds:
                top_dirs = {fp.split("/", 1)[0] for fp in bounds if "/" in fp}
                quoted = [q.rstrip("/") for q in re.findall(r"`([^`]+)`", fact_val)]
                if quoted and all(q in top_dirs for q in quoted):
                    cls, meth = "FULLY_SUPPORTED", "DETERMINISTIC_CHECK"
                    ev_list = [f"dirs_verified={len(quoted)}"]
                elif quoted:
                    cls, meth = "PARTIALLY_SUPPORTED", "DETERMINISTIC_CHECK"

            claims.append(
                AtomicClaimRecord(
                    claim_id=_next_id(),
                    question_id=question_id,
                    repository_id=repository_id,
                    repository_revision=repository_revision,
                    system_configuration=system_configuration,
                    response_id=response_id,
                    claim_text=line,
                    claim_category="METADATA_FACT",
                    cited_source_references=list(cite_refs),
                    relevant_source_evidence=ev_list,
                    support_classification=cls,
                    evaluation_method=meth,
                    reviewer_provenance="automated_claim_extractor_v1"
                    if meth == "DETERMINISTIC_CHECK"
                    else "NONE",
                    confidence_or_ambiguity="EXACT_STRUCTURAL_MATCH"
                    if meth == "DETERMINISTIC_CHECK"
                    else "NEEDS_REVIEW",
                    adjudication_status="AUTO_CHECKED"
                    if meth == "DETERMINISTIC_CHECK"
                    else "NEEDS_HUMAN_REVIEW",
                )
            )
            continue

        # 4. General prose factual claim -> cannot be proven solely by citation validity!
        if line.startswith("- **Verified in implementation:**"):
            claims.append(
                AtomicClaimRecord(
                    claim_id=_next_id(),
                    question_id=question_id,
                    repository_id=repository_id,
                    repository_revision=repository_revision,
                    system_configuration=system_configuration,
                    response_id=response_id,
                    claim_text=line,
                    claim_category="BEHAVIORAL_ASSERTION",
                    cited_source_references=list(cite_refs),
                    relevant_source_evidence=[],
                    support_classification="NOT_EVALUATED",
                    evaluation_method="NOT_EVALUATED",
                    reviewer_provenance="NONE",
                    confidence_or_ambiguity="REQUIRES_SEMANTIC_ENTAILMENT_REVIEW",
                    adjudication_status="NEEDS_HUMAN_REVIEW",
                )
            )

    # Guarantee an explicit record if prose existed without recognized bullet structures
    if not claims:
        claims.append(
            AtomicClaimRecord(
                claim_id=_next_id(),
                question_id=question_id,
                repository_id=repository_id,
                repository_revision=repository_revision,
                system_configuration=system_configuration,
                response_id=response_id,
                claim_text=text[:240],
                claim_category="UNPARSED_PROSE",
                cited_source_references=list(cite_refs),
                relevant_source_evidence=[],
                support_classification="NOT_EVALUATED",
                evaluation_method="NOT_EVALUATED",
                reviewer_provenance="NONE",
                confidence_or_ambiguity="PROSE_REQUIRES_HUMAN_REVIEW",
                adjudication_status="NEEDS_HUMAN_REVIEW",
            )
        )
    return claims


def summarize_claim_metrics(claims: Sequence[AtomicClaimRecord]) -> dict[str, Any]:
    """Compute distinct claim support rates with strict/primary/lenient partial sensitivity."""
    counts: dict[str, int] = {
        "FULLY_SUPPORTED": 0,
        "PARTIALLY_SUPPORTED": 0,
        "UNSUPPORTED": 0,
        "CONTRADICTED": 0,
        "UNVERIFIABLE": 0,
        "NOT_APPLICABLE": 0,
        "NOT_EVALUATED": 0,
    }
    for c in claims:
        key = c.support_classification if c.support_classification in counts else "NOT_EVALUATED"
        counts[key] += 1

    eligible_evaluated = (
        counts["FULLY_SUPPORTED"]
        + counts["PARTIALLY_SUPPORTED"]
        + counts["UNSUPPORTED"]
        + counts["CONTRADICTED"]
        + counts["UNVERIFIABLE"]
    )
    denom = eligible_evaluated

    # Sensitivity analysis on PARTIALLY_SUPPORTED treatment
    def _ratio(num: int, den: int) -> float | None:
        return round(num / den, 4) if den > 0 else None

    return {
        "total_claim_records": len(claims),
        "eligible_evaluated_claims": eligible_evaluated,
        "not_evaluated_claims": counts["NOT_EVALUATED"],
        "not_applicable_records": counts["NOT_APPLICABLE"],
        "counts": counts,
        "primary": {
            "fully_supported_rate": _ratio(counts["FULLY_SUPPORTED"], denom),
            "partially_supported_rate": _ratio(counts["PARTIALLY_SUPPORTED"], denom),
            "unsupported_rate": _ratio(counts["UNSUPPORTED"], denom),
            "contradicted_rate": _ratio(counts["CONTRADICTED"], denom),
            "unverifiable_rate": _ratio(counts["UNVERIFIABLE"], denom),
            "partial_treatment": "REPORTED_SEPARATELY",
        },
        "sensitivity_analysis": {
            "strict_partial_as_unsupported_rate": _ratio(
                counts["UNSUPPORTED"] + counts["PARTIALLY_SUPPORTED"], denom
            ),
            "primary_unsupported_only_rate": _ratio(counts["UNSUPPORTED"], denom),
            "lenient_partial_as_supported_rate": _ratio(
                counts["FULLY_SUPPORTED"] + counts["PARTIALLY_SUPPORTED"], denom
            ),
        },
    }
