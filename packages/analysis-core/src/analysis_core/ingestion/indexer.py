"""Repository file indexing, manifest discovery, and language aggregation."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from analysis_core.ingestion.language_detector import SupportTier, detect_language

IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".next",
        ".turbo",
        "dist",
        "build",
        "out",
        "coverage",
        "target",
        "vendor",
    }
)

MANIFEST_FILENAMES: frozenset[str] = frozenset(
    {
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "pnpm-workspace.yaml",
        "yarn.lock",
        "tsconfig.json",
        "tsconfig.base.json",
        "pyproject.toml",
        "requirements.txt",
        "requirements-dev.txt",
        "setup.py",
        "setup.cfg",
        "pipfile",
        "pipfile.lock",
        "poetry.lock",
        "uv.lock",
        "docker-compose.yml",
        "docker-compose.yaml",
        "dockerfile",
        "go.mod",
        "cargo.toml",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "composer.json",
        "schema.prisma",
    }
)

BINARY_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".zip",
        ".tar",
        ".gz",
        ".woff",
        ".woff2",
        ".ttf",
        ".eot",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".pyc",
        ".class",
        ".jar",
        ".sqlite",
        ".sqlite3",
        ".db",
    }
)


@dataclass(frozen=True)
class IndexedFile:
    """Normalized metadata record for a single repository file."""

    path: str
    extension: str
    language: str | None
    support_tier: SupportTier
    size_bytes: int
    line_count: int
    sha256: str
    is_binary: bool
    is_ignored: bool
    is_manifest: bool


@dataclass
class LanguageAggregate:
    """Per-language counts computed from non-ignored repository files."""

    language: str
    support_tier: SupportTier
    file_count: int = 0
    line_count: int = 0
    byte_count: int = 0
    frameworks: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RepositoryIndexResult:
    """Complete file index and summary produced by indexing an extracted repository."""

    files: list[IndexedFile]
    manifests: list[str]
    languages: list[LanguageAggregate]
    total_files: int
    analyzed_files: int
    ignored_files: int
    total_bytes: int


def _inspect_file(file_path: Path, extension: str) -> tuple[bool, int, str]:
    """Read a file in a single streaming pass to detect binary data, count lines, and hash."""
    known_binary = extension.lower() in BINARY_EXTENSIONS
    hasher = hashlib.sha256()
    line_count = 0
    ends_with_newline = False
    has_bytes = False
    is_binary = known_binary

    try:
        with file_path.open("rb") as fh:
            first_chunk = fh.read(65_536)
            if first_chunk:
                has_bytes = True
                hasher.update(first_chunk)
                if not is_binary and b"\x00" in first_chunk[:8192]:
                    is_binary = True
                if not is_binary:
                    line_count += first_chunk.count(b"\n")
                    ends_with_newline = first_chunk.endswith(b"\n")
                while True:
                    chunk = fh.read(65_536)
                    if not chunk:
                        break
                    hasher.update(chunk)
                    if not is_binary:
                        line_count += chunk.count(b"\n")
                        ends_with_newline = chunk.endswith(b"\n")
    except OSError:
        return True, 0, ""

    if not is_binary and has_bytes and not ends_with_newline:
        line_count += 1
    return is_binary, line_count, hasher.hexdigest()


def _is_manifest_file(relative_posix: str) -> bool:
    p = PurePosixPath(relative_posix)
    name = p.name.lower()
    if name in MANIFEST_FILENAMES:
        return True
    if name.startswith("requirements") and name.endswith(".txt"):
        return True
    parts_lower = [part.lower() for part in p.parts[:-1]]
    return name.endswith(".txt") and "requirements" in parts_lower


def index_repository(repo_root: Path) -> RepositoryIndexResult:
    """Walk an extracted repository directory safely and build a normalized file index."""
    indexed: list[IndexedFile] = []
    manifests: list[str] = []
    lang_map: dict[str, LanguageAggregate] = {}
    ignored_count = 0
    total_bytes = 0

    def _walk(current_path: Path, rel_prefix: str, in_ignored_dir: bool) -> None:
        nonlocal ignored_count, total_bytes
        dir_entries: list[os.DirEntry[str]] = []
        file_entries: list[os.DirEntry[str]] = []
        try:
            with os.scandir(current_path) as it:
                for entry in it:
                    if entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        dir_entries.append(entry)
                    elif entry.is_file(follow_symlinks=False):
                        file_entries.append(entry)
        except OSError:
            return

        file_entries.sort(key=lambda e: e.name)
        for fentry in file_entries:
            rel_posix = f"{rel_prefix}/{fentry.name}" if rel_prefix else fentry.name
            ext = PurePosixPath(fentry.name).suffix.lower()
            try:
                size_bytes = fentry.stat(follow_symlinks=False).st_size
            except OSError:
                continue
            fpath = Path(fentry.path)
            is_bin, line_count, digest = _inspect_file(fpath, ext)
            language, tier = detect_language(rel_posix)
            is_manifest = not in_ignored_dir and _is_manifest_file(rel_posix)

            indexed.append(
                IndexedFile(
                    path=rel_posix,
                    extension=ext,
                    language=language,
                    support_tier=tier,
                    size_bytes=size_bytes,
                    line_count=line_count,
                    sha256=digest,
                    is_binary=is_bin,
                    is_ignored=in_ignored_dir,
                    is_manifest=is_manifest,
                )
            )
            total_bytes += size_bytes

            if is_manifest:
                manifests.append(rel_posix)

            if not in_ignored_dir and language is not None:
                agg = lang_map.get(language)
                if agg is None:
                    agg = LanguageAggregate(language=language, support_tier=tier)
                    lang_map[language] = agg
                agg.file_count += 1
                agg.line_count += line_count
                agg.byte_count += size_bytes

        dir_entries.sort(key=lambda e: e.name)
        for dentry in dir_entries:
            if dentry.name.lower() in IGNORED_DIRS:
                ignored_count += 1
                continue
            sub_rel = f"{rel_prefix}/{dentry.name}" if rel_prefix else dentry.name
            _walk(Path(dentry.path), sub_rel, in_ignored_dir)

    _walk(repo_root, "", False)

    languages = sorted(lang_map.values(), key=lambda item: (-item.file_count, item.language))
    analyzed_files = sum(1 for item in indexed if not item.is_ignored)

    return RepositoryIndexResult(
        files=indexed,
        manifests=manifests,
        languages=languages,
        total_files=len(indexed),
        analyzed_files=analyzed_files,
        ignored_files=ignored_count,
        total_bytes=total_bytes,
    )
