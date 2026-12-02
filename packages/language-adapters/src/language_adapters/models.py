"""Normalized AST/CST extraction models shared across all language adapters."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field


class SymbolKind(enum.StrEnum):
    """Normalized symbol types extracted from source code."""

    FUNCTION = "FUNCTION"
    ASYNC_FUNCTION = "ASYNC_FUNCTION"
    CLASS = "CLASS"
    METHOD = "METHOD"


@dataclass(frozen=True)
class ExtractedSymbol:
    """Function, method, or class extracted with line-level evidence and complexity."""

    kind: SymbolKind
    name: str
    qualified_name: str
    start_line: int
    end_line: int
    line_count: int
    cyclomatic_complexity: int
    max_nesting: int
    parameter_count: int
    is_async: bool
    decorators: list[str] = field(default_factory=list)
    evidence_source: str = "AST"


@dataclass(frozen=True)
class ExtractedImport:
    """Import or require statement extracted with line reference."""

    source_module: str
    imported_names: list[str]
    line_number: int
    is_relative: bool
    evidence_source: str = "AST"


@dataclass(frozen=True)
class FileParseResult:
    """Complete static parse output for a single source file."""

    file_path: str
    language: str
    parser_backend: str
    loc: int
    sloc: int
    symbols: list[ExtractedSymbol] = field(default_factory=list)
    imports: list[ExtractedImport] = field(default_factory=list)
    parse_errors: list[str] = field(default_factory=list)
    unsupported_constructs: list[str] = field(default_factory=list)
