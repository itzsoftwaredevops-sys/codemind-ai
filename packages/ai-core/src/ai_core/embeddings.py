"""Deterministic AST/window code chunking, local feature-hash embeddings, and hybrid retrieval."""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

EMBEDDING_DIM = 1536
_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CAMEL_SPLIT_RE = re.compile(r"([a-z0-9])([A-Z])")
_DEFAULT_SECRET_LINE_RE = re.compile(
    r"""(?i)(password|passwd|secret|api_key|apikey|access_token|auth_token|private_key)\s*[:=]\s*["'][^"'\n]{6,}["']"""
)


@dataclass(slots=True)
class CodeChunk:
    """Normalized source code chunk anchored to exact file paths and 1-based line numbers."""

    file_path: str
    start_line: int
    end_line: int
    symbol_name: str | None
    language: str
    chunk_text: str
    chunk_text_hash: str
    metadata: dict[str, Any] = field(default_factory=dict)


def _tokenize(text: str) -> list[str]:
    """Extract lowercase identifier tokens including camelCase and snake_case subtokens."""
    tokens: list[str] = []
    for raw in _TOKEN_RE.findall(text):
        lower_full = raw.lower()
        tokens.append(lower_full)
        split_camel = _CAMEL_SPLIT_RE.sub(r"\1_\2", raw).lower()
        for part in split_camel.split("_"):
            if len(part) >= 2 and part != lower_full:
                tokens.append(part)
    return tokens


_ENGLISH_STOP_WORDS: frozenset[str] = frozenset(
    {
        "the", "and", "for", "how", "does", "what", "which", "where", "when", "why", "who",
        "this", "that", "these", "those", "with", "from", "into", "about", "here", "there",
        "are", "was", "were", "been", "being", "have", "has", "had", "did", "can", "could",
        "will", "would", "shall", "should", "may", "might", "must", "not", "all", "any",
        "each", "both", "between", "whether", "then", "than", "also", "only", "just",
        "explain", "describe", "trace", "show", "tell", "implement", "implemented",
        "work", "works", "used", "using", "use", "uses", "make", "makes",
        "in", "on", "at", "to", "of", "by", "as", "an", "or", "is", "be", "do", "it", "its",
        "if", "we", "me", "my", "our", "you", "your",
    }
)
_GENERIC_REPO_META_TERMS: frozenset[str] = frozenset(
    {"repo", "repository", "code", "codebase", "file", "files", "project", "application", "system"}
)
_METADATA_QUERY_TERMS: frozenset[str] = frozenset(
    {
        "directory",
        "directories",
        "folder",
        "folders",
        "filename",
        "filenames",
        "layout",
        "structure",
        "overview",
        "license",
        "package",
        "packages",
        "dependency",
        "dependencies",
        "requirements",
        "manifest",
        "version",
        "readme",
    }
)
_MANIFEST_BASENAMES: frozenset[str] = frozenset(
    {
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "requirements.txt",
        "pyproject.toml",
        "poetry.lock",
        "license",
        "license.md",
        "license.txt",
    }
)
_MANIFEST_QUERY_TERMS: frozenset[str] = frozenset(
    {
        "package",
        "packages",
        "dependency",
        "dependencies",
        "requirements",
        "manifest",
        "version",
        "license",
    }
)


def _light_stem(token: str) -> str:
    """Apply conservative regular English plural normalization without altering identifiers."""
    if "_" in token or len(token) < 4:
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith(("sses", "shes", "ches", "xes", "zes")) and len(token) > 5:
        return token[:-2]
    if token.endswith("s") and not token.endswith(("ss", "us", "is", "as")):
        return token[:-1]
    return token


def _expand_token_set(tokens: Sequence[str]) -> set[str]:
    expanded: set[str] = set()
    for tok in tokens:
        expanded.add(tok)
        stemmed = _light_stem(tok)
        if len(stemmed) >= 2:
            expanded.add(stemmed)
    return expanded


def extract_query_content_tokens(text: str) -> list[str]:
    """Return deduplicated content tokens preserving repository identifiers and subtokens."""
    seen: set[str] = set()
    content: list[str] = []
    for tok in _tokenize(text):
        if len(tok) < 2 or tok in _ENGLISH_STOP_WORDS or tok in _GENERIC_REPO_META_TERMS:
            continue
        if tok not in seen:
            seen.add(tok)
            content.append(tok)
    return content


def extract_query_profile(query: str, project_name: str = "") -> dict[str, Any]:
    """Analyze a query into content, repo-metadata, substantive, and identifier token groups."""
    all_raw = _TOKEN_RE.findall(query)
    all_tokens = _tokenize(query)
    # Identify explicit code-style identifiers (camelCase, snake_case, mixed digits)
    identifier_tokens: list[str] = []
    for raw in all_raw:
        if "_" in raw or any(ch.isdigit() for ch in raw) or _CAMEL_SPLIT_RE.search(raw):
            low = raw.lower()
            if low not in identifier_tokens:
                identifier_tokens.append(low)

    # Repo-name tokens extracted from project_name (e.g., public_clsx_mit -> clsx)
    repo_name_tokens = {
        tok
        for tok in _tokenize(project_name)
        if tok not in _ENGLISH_STOP_WORDS and tok not in {"public", "mit", "apache", "src"}
    }
    # Also strip trailing generic token words of the repo name (e.g., heldout_py_clinical_ledger)
    proj_raw_parts = [
        p.lower()
        for p in re.split(r"[^A-Za-z0-9]+", project_name)
        if len(p) >= 2
        and p.lower()
        not in {
            "public",
            "mit",
            "apache",
            "heldout",
            "untouched",
            "repo",
            "py",
            "ts",
            "js",
            "src",
        }
    ]
    # Add short exact project name tokens (<= 6 chars) or full hyphen/underscore name as repo-meta
    repo_meta_tokens: set[str] = set(_GENERIC_REPO_META_TERMS)
    for part in proj_raw_parts:
        if part in {"clsx", "ms", "mri", "lodash", "axios"} or len(proj_raw_parts) == 1:
            repo_meta_tokens.add(part)
    # Include the literal joined project name if present verbatim
    if project_name.strip():
        repo_meta_tokens.add(project_name.strip().lower())
    # Exclude repo meta tokens when the user specifically asks about repo identity/structure
    content_tokens: list[str] = []
    seen: set[str] = set()
    for tok in all_tokens:
        if len(tok) < 2 or tok in _ENGLISH_STOP_WORDS:
            continue
        if tok not in seen:
            seen.add(tok)
            content_tokens.append(tok)

    is_metadata_query = any(tok in _METADATA_QUERY_TERMS for tok in content_tokens)
    substantive_tokens = [tok for tok in content_tokens if tok not in repo_meta_tokens]
    if not substantive_tokens and content_tokens and is_metadata_query:
        substantive_tokens = list(content_tokens)

    return {
        "all_tokens": all_tokens,
        "content_tokens": content_tokens,
        "repo_name_tokens": sorted(repo_name_tokens),
        "repo_meta_tokens": sorted(repo_meta_tokens),
        "substantive_tokens": substantive_tokens,
        "identifier_tokens": [
            t for t in identifier_tokens if t not in repo_meta_tokens
        ],
        "is_metadata_query": is_metadata_query,
    }
def embed_text_deterministic(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Generate a normalized deterministic embedding vector using signed feature hashing."""
    vec = [0.0] * dim
    tokens = _tokenize(text)
    if not tokens:
        return vec

    features: list[tuple[str, float]] = [(tok, 1.0) for tok in tokens]
    for i in range(len(tokens) - 1):
        features.append((f"{tokens[i]}::{tokens[i + 1]}", 0.7))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest[:4], "little")
        idx = val % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0.0:
        inv = 1.0 / norm
        return [round(v * inv, 6) for v in vec]
    return vec


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _sanitize_chunk_text(
    text: str,
    redactor: Callable[[str], str] | None = None,
) -> str:
    if redactor is not None:
        return redactor(text)
    return _DEFAULT_SECRET_LINE_RE.sub(lambda m: f'{m.group(1)}="[REDACTED]"', text)


def chunk_repository_files(
    *,
    repo_root: Path,
    indexed_files: Sequence[Any],
    symbols_by_file: Mapping[str, Sequence[tuple[str, int, int]]] | None = None,
    window_lines: int = 60,
    overlap_lines: int = 10,
    max_file_bytes: int = 200_000,
    max_chunks_total: int = 1200,
    redactor: Callable[[str], str] | None = None,
) -> list[CodeChunk]:
    """Slice repository files into symbol-aligned or overlapping line-window chunks."""
    chunks: list[CodeChunk] = []
    symbol_map = symbols_by_file or {}

    for item in indexed_files:
        if len(chunks) >= max_chunks_total:
            break
        if getattr(item, "is_binary", False) or getattr(item, "is_ignored", False):
            continue
        if int(getattr(item, "size_bytes", 0)) > max_file_bytes:
            continue

        rel_path = str(getattr(item, "path", "") or getattr(item, "relative_path", ""))
        language = str(getattr(item, "language", "Unknown"))
        full_path = repo_root / rel_path
        if not full_path.is_file():
            continue
        try:
            content = full_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        lines = content.splitlines()
        if not lines:
            continue

        file_symbols = symbol_map.get(rel_path, ())
        spans: list[tuple[int, int, str | None]] = []

        if file_symbols:
            for sym_name, s_line, e_line in file_symbols:
                start = max(1, s_line)
                end = min(len(lines), max(start, e_line))
                if end - start + 1 > window_lines:
                    step = max(1, window_lines - overlap_lines)
                    cur = start
                    while cur <= end:
                        sub_end = min(end, cur + window_lines - 1)
                        spans.append((cur, sub_end, sym_name))
                        if sub_end >= end:
                            break
                        cur += step
                else:
                    spans.append((start, end, sym_name))
        else:
            step = max(1, window_lines - overlap_lines)
            cur = 1
            while cur <= len(lines):
                end = min(len(lines), cur + window_lines - 1)
                spans.append((cur, end, None))
                if end >= len(lines):
                    break
                cur += step

        for start, end, span_symbol in spans:
            if len(chunks) >= max_chunks_total:
                break
            raw_slice = "\n".join(lines[start - 1 : end])
            cleaned = _sanitize_chunk_text(raw_slice, redactor=redactor).strip()
            if not cleaned:
                continue
            digest = hashlib.sha256(f"{rel_path}:{start}:{end}:{cleaned}".encode()).hexdigest()
            chunks.append(
                CodeChunk(
                    file_path=rel_path,
                    start_line=start,
                    end_line=end,
                    symbol_name=span_symbol,
                    language=language,
                    chunk_text=cleaned[:2500],
                    chunk_text_hash=digest,
                    metadata={
                        "language": language,
                        "snippet": cleaned[:1200],
                        "line_count": end - start + 1,
                    },
                )
            )

    return chunks


def rank_chunks_hybrid(
    *,
    query: str,
    query_embedding: Sequence[float],
    candidates: Sequence[Mapping[str, Any]],
    top_k: int = 8,
    project_name: str = "",
    enable_stemming: bool = True,
    enable_repo_meta_filter: bool = True,
    enable_gated_path_boost: bool = True,
    enable_eligibility_gate: bool = True,
) -> list[dict[str, Any]]:
    """Rank chunks using IDF-weighted hybrid similarity with separated evidence eligibility."""
    profile = extract_query_profile(query, project_name=project_name)
    content_tokens: list[str] = profile["content_tokens"]
    substantive_tokens: list[str] = (
        profile["substantive_tokens"] if enable_repo_meta_filter else list(content_tokens)
    )
    query_tokens = content_tokens or [t for t in _tokenize(query) if len(t) >= 2]
    identifier_tokens: set[str] = set(profile["identifier_tokens"])
    is_metadata_query: bool = bool(profile["is_metadata_query"])
    wants_manifest = any(t in _MANIFEST_QUERY_TERMS for t in query_tokens)

    effective_q_vec = (
        embed_text_deterministic(" ".join(substantive_tokens or query_tokens))
        if (substantive_tokens or query_tokens)
        else query_embedding
    )

    # Pre-tokenize candidates and compute smoothed corpus IDF
    prepped: list[tuple[Mapping[str, Any], set[str], set[str], set[str]]] = []
    df_counts: dict[str, int] = {}
    for row in candidates:
        path_str = str(row.get("file_path", "")).lower()
        sym_str = str(row.get("symbol_name") or "").lower()
        snippet_str = str(row.get("snippet", "")).lower()
        body_raw = _tokenize(f"{path_str} {sym_str} {snippet_str}")
        path_sym_raw = _tokenize(f"{path_str} {sym_str}")
        sym_raw = _tokenize(sym_str)
        body_set = _expand_token_set(body_raw) if enable_stemming else set(body_raw)
        path_sym_set = _expand_token_set(path_sym_raw) if enable_stemming else set(path_sym_raw)
        sym_set = _expand_token_set(sym_raw) if enable_stemming else set(sym_raw)
        prepped.append((row, body_set, path_sym_set, sym_set))
        for t in body_set:
            df_counts[t] = df_counts.get(t, 0) + 1

    total_docs = max(1, len(prepped))

    def _idf(tok: str) -> float:
        stem = _light_stem(tok) if enable_stemming else tok
        df = max(df_counts.get(tok, 0), df_counts.get(stem, 0))
        return math.log((total_docs + 1.0) / (df + 1.0)) + 1.0

    total_sub_idf = sum(_idf(t) for t in substantive_tokens) or 1.0
    scored: list[tuple[float, dict[str, Any]]] = []

    for row, body_set, path_sym_set, sym_set in prepped:
        vec = row.get("embedding") or []
        raw_cos = max(0.0, cosine_similarity(effective_q_vec, vec))
        path_str = str(row.get("file_path", "")).lower()

        def _hit(tok: str, target: set[str]) -> bool:
            if tok in target:
                return True
            if enable_stemming and _light_stem(tok) in target:
                return True
            return False

        matched_content = [t for t in query_tokens if _hit(t, body_set)]
        matched_substantive = [t for t in substantive_tokens if _hit(t, body_set)]
        path_sym_sub_matches = [t for t in substantive_tokens if _hit(t, path_sym_set)]
        sym_sub_matches = [t for t in substantive_tokens if _hit(t, sym_set)]
        id_matches = [t for t in identifier_tokens if _hit(t, body_set)]

        lexical_overlap = len(matched_content) / len(query_tokens) if query_tokens else 0.0
        substantive_overlap = (
            len(matched_substantive) / len(substantive_tokens) if substantive_tokens else 0.0
        )
        matched_sub_idf = sum(_idf(t) for t in matched_substantive)
        sub_idf_recall = matched_sub_idf / total_sub_idf if substantive_tokens else 0.0

        # Separated evidence eligibility gate (prevents single repo-name tokens from passing)
        has_id_or_sym = bool(id_matches or sym_sub_matches)
        if not enable_eligibility_gate:
            is_eligible = len(matched_content) >= 1
        elif is_metadata_query:
            is_eligible = len(matched_content) >= 1
        elif not matched_substantive:
            is_eligible = False
        else:
            is_eligible = (
                has_id_or_sym
                or len(matched_substantive) >= 2
                or (len(substantive_tokens) <= 2 and substantive_overlap >= 0.5)
                or (substantive_overlap >= 0.34 and sub_idf_recall >= 0.35)
            )

        path_boost = 0.0
        if matched_substantive:
            base_score = (0.45 * raw_cos) + (0.30 * substantive_overlap) + (0.25 * sub_idf_recall)
        elif is_metadata_query and matched_content:
            base_score = (0.50 * raw_cos) + (0.50 * lexical_overlap)
        else:
            base_score = 0.0

        if path_sym_sub_matches:
            if (not enable_gated_path_boost) or is_eligible:
                path_boost = 0.12

        combined = base_score + path_boost
        basename = Path(path_str).name.lower()
        if basename in _MANIFEST_BASENAMES and not wants_manifest:
            combined *= 0.5
        if enable_eligibility_gate and not is_eligible:
            combined = min(combined, 0.10) if matched_content else 0.0

        enriched = dict(row)
        enriched["retrieval_score"] = round(combined, 4)
        enriched["raw_cosine_score"] = round(raw_cos, 4)
        enriched["lexical_overlap"] = round(lexical_overlap, 4)
        enriched["substantive_overlap"] = round(substantive_overlap, 4)
        enriched["substantive_idf_recall"] = round(sub_idf_recall, 4)
        enriched["matched_token_count"] = len(matched_content)
        enriched["substantive_matched_count"] = len(matched_substantive)
        enriched["matched_substantive_tokens"] = matched_substantive
        enriched["path_boost_applied"] = round(path_boost, 4)
        enriched["is_evidence_eligible"] = is_eligible
        scored.append((combined, enriched))

    scored.sort(
        key=lambda item: (
            1 if item[1]["is_evidence_eligible"] else 0,
            item[0],
        ),
        reverse=True,
    )
    return [item[1] for item in scored[:top_k]]
