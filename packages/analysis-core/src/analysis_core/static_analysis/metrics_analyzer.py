"""Measured code complexity, duplication, and heuristic maintainability metrics."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from pathlib import Path

from language_adapters.models import FileParseResult, SymbolKind


@dataclass(frozen=True)
class DuplicationBlock:
    """Identical normalized multi-line block appearing in two locations."""

    file_a: str
    line_a: int
    file_b: str
    line_b: int
    line_count: int


@dataclass(frozen=True)
class QualityMetricRecord:
    """Normalized quality metric record (explicitly tagged MEASURED vs HEURISTIC)."""

    scope: str
    file_path: str | None
    symbol_name: str | None
    loc: int
    cyclomatic_complexity: int
    max_nesting: int
    duplication_pct: float
    maintainability_score: float
    metric_kind: str
    details: dict[str, object] = field(default_factory=dict)


@dataclass
class QualityAnalysisResult:
    """Complete code quality and duplication summary for an analysis run."""

    records: list[QualityMetricRecord] = field(default_factory=list)
    duplications: list[DuplicationBlock] = field(default_factory=list)
    total_loc: int = 0
    total_sloc: int = 0
    total_functions: int = 0
    total_classes: int = 0
    avg_complexity: float = 0.0
    max_complexity: int = 0
    duplication_pct: float = 0.0
    heuristic_maintainability: float = 100.0


def _heuristic_maintainability_index(
    *,
    sloc: int,
    avg_complexity: float,
    duplication_pct: float,
) -> float:
    """Compute a 0-100 heuristic maintainability indicator (explicitly non-measured)."""
    if sloc <= 0:
        return 100.0
    volume_penalty = math.log1p(sloc) * 4.5
    complexity_penalty = max(avg_complexity - 1.0, 0.0) * 3.2
    dup_penalty = duplication_pct * 0.45
    raw = 100.0 - volume_penalty - complexity_penalty - dup_penalty
    return round(max(0.0, min(100.0, raw)), 2)


def merge_duplication_blocks(blocks: list[DuplicationBlock]) -> list[DuplicationBlock]:
    """Merge overlapping, adjacent, or nested duplicate-window pairs into contiguous regions."""
    if not blocks:
        return []

    grouped: dict[tuple[str, str], list[DuplicationBlock]] = {}
    for blk in blocks:
        a_key = (blk.file_a, blk.line_a)
        b_key = (blk.file_b, blk.line_b)
        if b_key < a_key:
            norm = DuplicationBlock(
                file_a=blk.file_b,
                line_a=blk.line_b,
                file_b=blk.file_a,
                line_b=blk.line_a,
                line_count=max(1, blk.line_count),
            )
        else:
            norm = DuplicationBlock(
                file_a=blk.file_a,
                line_a=blk.line_a,
                file_b=blk.file_b,
                line_b=blk.line_b,
                line_count=max(1, blk.line_count),
            )
        grouped.setdefault((norm.file_a, norm.file_b), []).append(norm)

    merged: list[DuplicationBlock] = []
    for (file_a, file_b), group in sorted(grouped.items()):
        ordered = sorted(group, key=lambda b: (b.line_a, b.line_b, -b.line_count))
        cur_a_start = ordered[0].line_a
        cur_a_end = ordered[0].line_a + ordered[0].line_count - 1
        cur_b_start = ordered[0].line_b
        cur_b_end = ordered[0].line_b + ordered[0].line_count - 1

        for nxt in ordered[1:]:
            nxt_a_end = nxt.line_a + nxt.line_count - 1
            nxt_b_end = nxt.line_b + nxt.line_count - 1
            if nxt.line_a <= cur_a_end + 1 and nxt.line_b <= cur_b_end + 1:
                cur_a_start = min(cur_a_start, nxt.line_a)
                cur_a_end = max(cur_a_end, nxt_a_end)
                cur_b_start = min(cur_b_start, nxt.line_b)
                cur_b_end = max(cur_b_end, nxt_b_end)
            else:
                merged.append(
                    DuplicationBlock(
                        file_a=file_a,
                        line_a=cur_a_start,
                        file_b=file_b,
                        line_b=cur_b_start,
                        line_count=max(cur_a_end - cur_a_start + 1, cur_b_end - cur_b_start + 1),
                    )
                )
                cur_a_start = nxt.line_a
                cur_a_end = nxt_a_end
                cur_b_start = nxt.line_b
                cur_b_end = nxt_b_end

        merged.append(
            DuplicationBlock(
                file_a=file_a,
                line_a=cur_a_start,
                file_b=file_b,
                line_b=cur_b_start,
                line_count=max(cur_a_end - cur_a_start + 1, cur_b_end - cur_b_start + 1),
            )
        )

    return merged


def _detect_duplications(
    repo_root: Path,
    parse_results: list[FileParseResult],
    *,
    window_lines: int = 6,
) -> tuple[list[DuplicationBlock], dict[str, int], int]:
    """Detect exact normalized 6-line duplicate blocks across parsed source files."""
    seen_hashes: dict[str, tuple[str, int]] = {}
    blocks: list[DuplicationBlock] = []
    duplicated_lines_per_file: dict[str, set[int]] = {}
    total_non_empty_lines = 0

    for parsed in parse_results:
        try:
            lines = (repo_root / parsed.file_path).read_text(
                encoding="utf-8", errors="ignore"
            ).splitlines()
        except OSError:
            continue

        normalized: list[tuple[int, str]] = []
        for idx, line in enumerate(lines, start=1):
            stripped = " ".join(line.strip().split())
            if not stripped or stripped.startswith(("#", "//", "/*", "*")):
                continue
            normalized.append((idx, stripped))

        total_non_empty_lines += len(normalized)
        if len(normalized) < window_lines:
            continue

        for start in range(0, len(normalized) - window_lines + 1):
            window = normalized[start : start + window_lines]
            chunk = "\n".join(text for _, text in window)
            if len(chunk) < 80:
                continue
            digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
            first_line = window[0][0]
            if digest in seen_hashes:
                orig_file, orig_line = seen_hashes[digest]
                if orig_file == parsed.file_path and abs(first_line - orig_line) < window_lines:
                    continue
                if len(blocks) < 100:
                    blocks.append(
                        DuplicationBlock(
                            file_a=orig_file,
                            line_a=orig_line,
                            file_b=parsed.file_path,
                            line_b=first_line,
                            line_count=window_lines,
                        )
                    )
                for line_no, _ in window:
                    duplicated_lines_per_file.setdefault(parsed.file_path, set()).add(line_no)
            else:
                seen_hashes[digest] = (parsed.file_path, first_line)

    dup_counts = {fp: len(line_set) for fp, line_set in duplicated_lines_per_file.items()}
    return merge_duplication_blocks(blocks), dup_counts, total_non_empty_lines


def analyze_quality_metrics(
    *,
    repo_root: Path,
    parse_results: list[FileParseResult],
) -> QualityAnalysisResult:
    """Compute measured file/function metrics and heuristic maintainability scores."""
    duplications, dup_counts, total_non_empty = _detect_duplications(repo_root, parse_results)
    total_dup_lines = sum(dup_counts.values())
    repo_dup_pct = (
        round((total_dup_lines / total_non_empty) * 100.0, 2) if total_non_empty > 0 else 0.0
    )

    records: list[QualityMetricRecord] = []
    all_func_complexities: list[int] = []
    total_loc = 0
    total_sloc = 0
    total_functions = 0
    total_classes = 0
    max_complexity = 0

    for parsed in parse_results:
        total_loc += parsed.loc
        total_sloc += parsed.sloc

        func_symbols = [
            s
            for s in parsed.symbols
            if s.kind in {SymbolKind.FUNCTION, SymbolKind.ASYNC_FUNCTION, SymbolKind.METHOD}
        ]
        class_symbols = [s for s in parsed.symbols if s.kind == SymbolKind.CLASS]
        total_functions += len(func_symbols)
        total_classes += len(class_symbols)

        file_max_cc = max((s.cyclomatic_complexity for s in func_symbols), default=1)
        file_avg_cc = (
            sum(s.cyclomatic_complexity for s in func_symbols) / len(func_symbols)
            if func_symbols
            else 1.0
        )
        file_max_nest = max((s.max_nesting for s in func_symbols), default=0)
        file_dup_lines = dup_counts.get(parsed.file_path, 0)
        file_dup_pct = (
            round(min(100.0, (file_dup_lines / max(parsed.sloc, 1)) * 100.0), 2)
            if parsed.sloc > 0
            else 0.0
        )
        file_maint = _heuristic_maintainability_index(
            sloc=parsed.sloc,
            avg_complexity=file_avg_cc,
            duplication_pct=file_dup_pct,
        )

        smells: list[str] = []
        if parsed.sloc >= 400:
            smells.append("LARGE_FILE")
        if file_dup_pct >= 15.0:
            smells.append("HIGH_DUPLICATION")
        if parsed.parse_errors:
            smells.append("SYNTAX_PARSE_ERRORS")

        records.append(
            QualityMetricRecord(
                scope="FILE",
                file_path=parsed.file_path,
                symbol_name=None,
                loc=parsed.loc,
                cyclomatic_complexity=file_max_cc,
                max_nesting=file_max_nest,
                duplication_pct=file_dup_pct,
                maintainability_score=file_maint,
                metric_kind="MEASURED",
                details={
                    "sloc": parsed.sloc,
                    "language": parsed.language,
                    "parser_backend": parsed.parser_backend,
                    "function_count": len(func_symbols),
                    "class_count": len(class_symbols),
                    "smells": smells,
                    "maintainability_is_heuristic": True,
                },
            )
        )

        for sym in func_symbols:
            all_func_complexities.append(sym.cyclomatic_complexity)
            if sym.cyclomatic_complexity > max_complexity:
                max_complexity = sym.cyclomatic_complexity

            sym_smells: list[str] = []
            if sym.cyclomatic_complexity >= 10:
                sym_smells.append("HIGH_COMPLEXITY_FUNCTION")
            if sym.line_count >= 50:
                sym_smells.append("LONG_FUNCTION")
            if sym.max_nesting >= 4:
                sym_smells.append("DEEP_NESTING")

            sym_maint = _heuristic_maintainability_index(
                sloc=sym.line_count,
                avg_complexity=float(sym.cyclomatic_complexity),
                duplication_pct=0.0,
            )
            records.append(
                QualityMetricRecord(
                    scope="FUNCTION",
                    file_path=parsed.file_path,
                    symbol_name=sym.qualified_name,
                    loc=sym.line_count,
                    cyclomatic_complexity=sym.cyclomatic_complexity,
                    max_nesting=sym.max_nesting,
                    duplication_pct=0.0,
                    maintainability_score=sym_maint,
                    metric_kind="MEASURED",
                    details={
                        "start_line": sym.start_line,
                        "end_line": sym.end_line,
                        "parameter_count": sym.parameter_count,
                        "is_async": sym.is_async,
                        "decorators": sym.decorators,
                        "smells": sym_smells,
                        "maintainability_is_heuristic": True,
                    },
                )
            )

    avg_cc = (
        round(sum(all_func_complexities) / len(all_func_complexities), 2)
        if all_func_complexities
        else 1.0
    )
    repo_maint = _heuristic_maintainability_index(
        sloc=total_sloc,
        avg_complexity=avg_cc,
        duplication_pct=repo_dup_pct,
    )

    records.insert(
        0,
        QualityMetricRecord(
            scope="REPO",
            file_path=None,
            symbol_name=None,
            loc=total_loc,
            cyclomatic_complexity=max_complexity or 1,
            max_nesting=max((r.max_nesting for r in records), default=0),
            duplication_pct=repo_dup_pct,
            maintainability_score=repo_maint,
            metric_kind="HEURISTIC",
            details={
                "sloc": total_sloc,
                "avg_cyclomatic_complexity": avg_cc,
                "total_functions": total_functions,
                "total_classes": total_classes,
                "duplication_blocks": len(duplications),
            },
        ),
    )

    return QualityAnalysisResult(
        records=records,
        duplications=duplications,
        total_loc=total_loc,
        total_sloc=total_sloc,
        total_functions=total_functions,
        total_classes=total_classes,
        avg_complexity=avg_cc,
        max_complexity=max_complexity,
        duplication_pct=repo_dup_pct,
        heuristic_maintainability=repo_maint,
    )
