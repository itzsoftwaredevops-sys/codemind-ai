"""Adapter registry resolving source files to supported static language adapters."""

from __future__ import annotations

from language_adapters.base import LanguageAdapter
from language_adapters.js_ts_adapter import JsTsAdapter
from language_adapters.models import FileParseResult
from language_adapters.python_adapter import PythonAdapter


class AdapterRegistry:
    """Ordered registry of static language parser adapters."""

    def __init__(self, adapters: list[LanguageAdapter] | None = None) -> None:
        self._adapters: list[LanguageAdapter] = adapters or []

    def register(self, adapter: LanguageAdapter) -> None:
        self._adapters.append(adapter)

    def resolve(self, relative_path: str) -> LanguageAdapter | None:
        for adapter in self._adapters:
            if adapter.supports(relative_path):
                return adapter
        return None

    def parse_file(self, relative_path: str, source_text: str) -> FileParseResult | None:
        adapter = self.resolve(relative_path)
        if adapter is None:
            return None
        return adapter.parse_file(relative_path, source_text)


def default_registry() -> AdapterRegistry:
    """Return registry preloaded with Python, TypeScript, and JavaScript adapters."""
    return AdapterRegistry(adapters=[PythonAdapter(), JsTsAdapter()])
