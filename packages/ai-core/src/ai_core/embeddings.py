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
        "combine", "calculate", "connect", "invoke", "stores", "expose", "verifies",
        "work", "works", "used", "using", "use", "uses", "make", "makes",
        "in", "on", "at", "to", "of", "by", "as", "an", "or", "is", "be", "do", "it", "its",
        "if", "we", "me", "my", "our", "you", "your", "repo", "repository", "code", "file",
        "files", "service", "project", "application", "system",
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
    }
)
_MANIFEST_QUERY_TERMS: frozenset[str] = frozenset(
    {"package", "packages", "dependency", "dependencies", "requirements", "manifest", "version"}
)


def extract_query_content_tokens(text: str) -> list[str]:
    """Return deduplicated content tokens preserving repository identifiers and subtokens."""
    seen: set[str] = set()
    content: list[str] = []
    for tok in _tokenize(text):
        if len(tok) < 2 or tok in _ENGLISH_STOP_WORDS:
            continue
        if tok not in seen:
            seen.add(tok)
            content.append(tok)
    return content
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
) -> list[dict[str, Any]]:
    """Rank persisted code chunks using vector cosine similarity plus lexical/path overlap."""
    content_tokens = extract_query_content_tokens(query)
    query_tokens = content_tokens or [t for t in _tokenize(query) if len(t) >= 2]
    wants_manifest = any(t in _MANIFEST_QUERY_TERMS for t in query_tokens)
    effective_q_vec = (
        embed_text_deterministic(" ".join(content_tokens)) if content_tokens else query_embedding
    )
    scored: list[tuple[float, dict[str, Any]]] = []

    for row in candidates:
        vec = row.get("embedding") or []
        vec_score = max(0.0, cosine_similarity(effective_q_vec, vec))

        path_str = str(row.get("file_path", "")).lower()
        sym_str = str(row.get("symbol_name") or "").lower()
        snippet_str = str(row.get("snippet", "")).lower()

        chunk_token_set = set(_tokenize(f"{path_str} {sym_str} {snippet_str}"))
        path_sym_token_set = set(_tokenize(f"{path_str} {sym_str}"))

        matched_tokens = [tok for tok in query_tokens if tok in chunk_token_set]
        path_sym_matches = [tok for tok in query_tokens if tok in path_sym_token_set]

        if not matched_tokens:
            combined = 0.0
            lexical_hits = 0.0
        else:
            lexical_hits = len(matched_tokens) / len(query_tokens)
            path_boost = 0.15 if path_sym_matches else 0.0
            combined = (0.65 * vec_score) + (0.35 * lexical_hits) + path_boost
            basename = Path(path_str).name.lower()
            if basename in _MANIFEST_BASENAMES and not wants_manifest:
                combined *= 0.5

        enriched = dict(row)
        enriched["retrieval_score"] = round(combined, 4)
        enriched["matched_token_count"] = len(matched_tokens)
        enriched["lexical_overlap"] = round(lexical_hits, 4)
        scored.append((combined, enriched))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:top_k]]
