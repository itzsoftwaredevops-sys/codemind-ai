"""Protocol interface for extensible language adapters."""

from __future__ import annotations

from typing import Protocol

from language_adapters.models import FileParseResult


class LanguageAdapter(Protocol):
    """Contract every language parser adapter must implement."""

    language_name: str

    def supports(self, relative_path: str) -> bool:
        """Return True if this adapter can parse the given repository relative path."""
        ...

    def parse_file(self, relative_path: str, source_text: str) -> FileParseResult:
        """Parse source text statically and return normalized symbols, imports, and metrics."""
        ...
