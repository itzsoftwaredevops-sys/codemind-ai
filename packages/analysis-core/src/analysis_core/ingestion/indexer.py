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


def _is_binary_file(file_path: Path, extension: str) -> bool:
    if extension.lower() in BINARY_EXTENSIONS:
        return True
    try:
        with file_path.open("rb") as fh:
            sample = fh.read(8192)
    except OSError:
        return True
    return b"\x00" in sample


def _count_lines_and_hash(file_path: Path, is_binary: bool) -> tuple[int, str]:
    hasher = hashlib.sha256()
    line_count = 0
    ends_with_newline = False
    has_bytes = False

    with file_path.open("rb") as fh:
        while True:
            chunk = fh.read(65_536)
            if not chunk:
                break
            has_bytes = True
            hasher.update(chunk)
            if not is_binary:
                line_count += chunk.count(b"\n")
                ends_with_newline = chunk.endswith(b"\n")

    if not is_binary and has_bytes and not ends_with_newline:
        line_count += 1
    return line_count, hasher.hexdigest()


def _is_manifest_file(relative_posix: str) -> bool:
    name = PurePosixPath(relative_posix).name.lower()
    if name in MANIFEST_FILENAMES:
        return True
    return name.startswith("requirements") and name.endswith(".txt")


def index_repository(repo_root: Path) -> RepositoryIndexResult:
    """Walk an extracted repository directory safely and build a normalized file index."""
    indexed: list[IndexedFile] = []
    manifests: list[str] = []
    lang_map: dict[str, LanguageAggregate] = {}
    ignored_count = 0
    total_bytes = 0

    for current_dir, dirnames, filenames in os.walk(repo_root, followlinks=False):
        current_path = Path(current_dir)
        rel_dir = current_path.relative_to(repo_root)
        dir_parts_lower = {part.lower() for part in rel_dir.parts}
        in_ignored_dir = bool(dir_parts_lower & IGNORED_DIRS)

        # Prune ignored directories early so we don't traverse huge node_modules/.git trees
        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            candidate = current_path / d
            if candidate.is_symlink():
                continue
            if d.lower() in IGNORED_DIRS:
                ignored_count += 1
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            fpath = current_path / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue

            rel_posix = fpath.relative_to(repo_root).as_posix()
            ext = PurePosixPath(rel_posix).suffix.lower()
            size_bytes = fpath.stat().st_size
            is_bin = _is_binary_file(fpath, ext)
            line_count, digest = _count_lines_and_hash(fpath, is_bin)
            language, tier = detect_language(rel_posix)
            is_manifest = not in_ignored_dir and _is_manifest_file(rel_posix)

            record = IndexedFile(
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
            indexed.append(record)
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
