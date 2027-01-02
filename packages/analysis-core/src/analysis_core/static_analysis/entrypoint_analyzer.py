"""Static repository entry-point discovery and metadata prioritization (Phase F)."""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from analysis_core.ingestion.indexer import IndexedFile

CONFIRMED_APP = "CONFIRMED_APP"
PROBABLE_APP = "PROBABLE_APP"
LIBRARY_EXPORT = "LIBRARY_EXPORT"
CLI_ENTRYPOINT = "CLI_ENTRYPOINT"
TEST_ENTRYPOINT = "TEST_ENTRYPOINT"
EXAMPLE_ENTRYPOINT = "EXAMPLE_ENTRYPOINT"
UNKNOWN_ENTRYPOINT = "UNKNOWN"

_CATEGORY_PRIORITY: dict[str, int] = {
    CONFIRMED_APP: 1,
    PROBABLE_APP: 2,
    LIBRARY_EXPORT: 3,
    CLI_ENTRYPOINT: 4,
    UNKNOWN_ENTRYPOINT: 5,
    EXAMPLE_ENTRYPOINT: 6,
    TEST_ENTRYPOINT: 7,
}

_APP_FACTORY_RE = re.compile(
    r"(?m)^\s*(?:def\s+create_app\s*\(|"
    r"[A-Za-z_][A-Za-z0-9_]*\s*=\s*(?:Flask|FastAPI|Starlette|Sanic|Bottle|Quart|Django)\s*\(|"
    r"application\s*=\s*get_wsgi_application\s*\(|"
    r"application\s*=\s*get_asgi_application\s*\(|"
    r"(?:const|let|var)\s+app\s*=\s*(?:express|fastify|new\s+Hono|new\s+Koa|polka)\s*\()"
)
_IF_MAIN_RE = re.compile(r"""(?m)^\s*if\s+__name__\s*==\s*['"]__main__['"]\s*:""")
_TEST_DIR_NAMES = frozenset({"test", "tests", "__tests__", "spec", "specs"})
_EXAMPLE_DIR_NAMES = frozenset({"example", "examples", "recipe", "recipes", "demo", "demos"})
_PRIMARY_SRC_DIRS = frozenset({"src", "app", "lib", "packages", "apps", "pkg", "core"})
_PY_BOOTSTRAP_NAMES = frozenset(
    {"app.py", "main.py", "autoapp.py", "server.py", "web.py", "run.py"}
)
_PY_CONFIRMED_NAMES = frozenset({"wsgi.py", "asgi.py", "manage.py"})
_JS_BOOTSTRAP_NAMES = frozenset(
    {"index.ts", "index.js", "server.ts", "server.js", "main.ts", "main.js", "app.ts", "app.js"}
)
_DOTFILE_NAMES = frozenset(
    {
        ".gitignore",
        ".gitattributes",
        ".editorconfig",
        ".flaskenv",
        ".env",
        ".env.example",
        ".eslintignore",
        ".eslintrc",
        ".eslintrc.yml",
        ".eslintrc.yaml",
        ".eslintrc.json",
        ".prettierrc",
        ".oxlintrc.json",
    }
)


@dataclass(frozen=True)
class EntrypointCandidate:
    """Classified repository entry point with explicit static discovery evidence."""

    file_path: str
    category: str
    evidence: str
    package_root: str
    priority_rank: int


def _normalize_rel(base_dir: str, raw_target: str, known_files: set[str]) -> str | None:
    cleaned = raw_target.strip().replace("\\", "/")
    if not cleaned or cleaned.startswith(("http://", "https://", "node:")):
        return None
    if cleaned.startswith("./"):
        cleaned = cleaned[2:]
    combined = f"{base_dir}/{cleaned}".lstrip("/") if base_dir else cleaned
    parts: list[str] = []
    for part in PurePosixPath(combined).parts:
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    norm = "/".join(parts)
    if norm in known_files:
        return norm
    # Try common source extensions when package.json omits extension or points to dist/
    for ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        if f"{norm}{ext}" in known_files:
            return f"{norm}{ext}"
    if norm.startswith("dist/") or "/dist/" in norm:
        alt = norm.replace("dist/", "src/", 1)
        for cand in (alt, re.sub(r"\.(c|m)?js$", ".ts", alt), re.sub(r"\.(c|m)?js$", ".js", alt)):
            if cand in known_files:
                return cand
    return None


def _extract_export_targets(exports_val: Any) -> list[str]:
    targets: list[str] = []
    if isinstance(exports_val, str):
        targets.append(exports_val)
    elif isinstance(exports_val, dict):
        for key in (".", "import", "default", "require", "types"):
            if key in exports_val:
                targets.extend(_extract_export_targets(exports_val[key]))
        if not targets:
            for val in exports_val.values():
                if isinstance(val, (str, dict)):
                    targets.extend(_extract_export_targets(val))
    return targets


def _is_test_path(rel_path: str) -> bool:
    parts = [p.lower() for p in PurePosixPath(rel_path).parts]
    name = parts[-1] if parts else ""
    if any(p in _TEST_DIR_NAMES for p in parts[:-1]):
        return True
    return (
        name.startswith("test_")
        or name.endswith(("_test.py", ".test.ts", ".test.js", ".spec.ts", ".spec.js"))
        or name in {"tests.py", "conftest.py"}
    )


def _is_example_path(rel_path: str) -> bool:
    parts = [p.lower() for p in PurePosixPath(rel_path).parts[:-1]]
    return any(p in _EXAMPLE_DIR_NAMES for p in parts)


def _is_dotfile_or_ci(rel_path: str) -> bool:
    parts = PurePosixPath(rel_path).parts
    if not parts:
        return False
    return parts[0].startswith(".") or parts[-1].lower() in _DOTFILE_NAMES


def _record(
    best: dict[str, EntrypointCandidate],
    *,
    file_path: str,
    category: str,
    evidence: str,
    package_root: str,
) -> None:
    rank = _CATEGORY_PRIORITY.get(category, 9)
    existing = best.get(file_path)
    if existing is None or rank < existing.priority_rank:
        best[file_path] = EntrypointCandidate(
            file_path=file_path,
            category=category,
            evidence=evidence,
            package_root=package_root or ".",
            priority_rank=rank,
        )


def _scan_package_json(
    repo_root: Path,
    manifest_rel: str,
    known_files: set[str],
    best: dict[str, EntrypointCandidate],
) -> None:
    if _is_example_path(manifest_rel) or _is_test_path(manifest_rel):
        return
    try:
        data = json.loads((repo_root / manifest_rel).read_text(encoding="utf-8", errors="ignore"))
    except (OSError, json.JSONDecodeError):
        return
    if not isinstance(data, dict):
        return
    base_dir = PurePosixPath(manifest_rel).parent.as_posix()
    base_dir = "" if base_dir == "." else base_dir
    pkg_root = base_dir or "."

    for field_name in ("main", "module"):
        val = data.get(field_name)
        if isinstance(val, str):
            resolved = _normalize_rel(base_dir, val, known_files)
            if resolved:
                _record(
                    best,
                    file_path=resolved,
                    category=LIBRARY_EXPORT,
                    evidence=f"{manifest_rel}:{field_name}={val}",
                    package_root=pkg_root,
                )

    exports_val = data.get("exports")
    if exports_val is not None:
        for target in _extract_export_targets(exports_val)[:6]:
            resolved = _normalize_rel(base_dir, target, known_files)
            if resolved:
                _record(
                    best,
                    file_path=resolved,
                    category=LIBRARY_EXPORT,
                    evidence=f"{manifest_rel}:exports->{target}",
                    package_root=pkg_root,
                )

    bin_val = data.get("bin")
    bin_targets: list[str] = []
    if isinstance(bin_val, str):
        bin_targets.append(bin_val)
    elif isinstance(bin_val, dict):
        bin_targets.extend(str(v) for v in bin_val.values() if isinstance(v, str))
    for target in bin_targets[:6]:
        resolved = _normalize_rel(base_dir, target, known_files)
        if resolved:
            _record(
                best,
                file_path=resolved,
                category=CLI_ENTRYPOINT,
                evidence=f"{manifest_rel}:bin->{target}",
                package_root=pkg_root,
            )

    # Monorepo package index fallback when package.json omits explicit main/exports
    if base_dir and not any(c.package_root == pkg_root for c in best.values()):
        for fallback in ("index.ts", "index.js", "src/index.ts", "src/index.js"):
            cand = f"{base_dir}/{fallback}"
            if cand in known_files:
                _record(
                    best,
                    file_path=cand,
                    category=LIBRARY_EXPORT,
                    evidence=f"{manifest_rel}:package_root_index",
                    package_root=pkg_root,
                )
                break


def _scan_pyproject_scripts(
    repo_root: Path,
    manifest_rel: str,
    known_files: set[str],
    best: dict[str, EntrypointCandidate],
) -> None:
    try:
        data = tomllib.loads(
            (repo_root / manifest_rel).read_text(encoding="utf-8", errors="ignore")
        )
    except (OSError, tomllib.TOMLDecodeError):
        return
    base_dir = PurePosixPath(manifest_rel).parent.as_posix()
    base_dir = "" if base_dir == "." else base_dir
    pkg_root = base_dir or "."

    scripts: dict[str, Any] = {}
    proj_scripts = data.get("project", {}).get("scripts")
    if isinstance(proj_scripts, dict):
        scripts.update(proj_scripts)
    poetry_scripts = data.get("tool", {}).get("poetry", {}).get("scripts")
    if isinstance(poetry_scripts, dict):
        scripts.update(poetry_scripts)

    for script_name, target in list(scripts.items())[:8]:
        mod_part = str(target).split(":", 1)[0].strip()
        if not mod_part:
            continue
        mod_path = mod_part.replace(".", "/")
        for prefix in ("", "src/"):
            for suffix in (".py", "/__init__.py"):
                cand = _normalize_rel(base_dir, f"{prefix}{mod_path}{suffix}", known_files)
                if cand:
                    _record(
                        best,
                        file_path=cand,
                        category=CLI_ENTRYPOINT,
                        evidence=f"{manifest_rel}:script:{script_name}={target}",
                        package_root=pkg_root,
                    )
                    break


def detect_repository_entrypoints(
    *,
    repo_root: Path,
    indexed_files: Sequence[IndexedFile],
) -> list[EntrypointCandidate]:
    """Discover and classify repository entry points with explicit static evidence."""
    active_files = [f for f in indexed_files if not f.is_ignored and not f.is_binary]
    known_files = {f.path for f in active_files}
    best: dict[str, EntrypointCandidate] = {}

    for f in active_files:
        name = PurePosixPath(f.path).name.lower()
        if name == "package.json":
            _scan_package_json(repo_root, f.path, known_files, best)
        elif name == "pyproject.toml":
            _scan_pyproject_scripts(repo_root, f.path, known_files, best)

    # Scan source files for framework factories, __main__, bootstrap, tests, and examples
    for f in active_files:
        rel = f.path
        if _is_dotfile_or_ci(rel):
            continue
        parts = PurePosixPath(rel).parts
        name = parts[-1].lower()
        depth = len(parts)
        pkg_root = (
            f"{parts[0]}/{parts[1]}" if depth >= 3 and parts[0] in {"packages", "apps"} else "."
        )

        if _is_test_path(rel):
            if depth <= 3 or name in {"conftest.py", "tests.py", "index.test.ts", "index.test.js"}:
                _record(
                    best,
                    file_path=rel,
                    category=TEST_ENTRYPOINT,
                    evidence="test_directory_or_naming_convention",
                    package_root=pkg_root,
                )
            continue

        if _is_example_path(rel):
            if name in _JS_BOOTSTRAP_NAMES or name in _PY_BOOTSTRAP_NAMES:
                _record(
                    best,
                    file_path=rel,
                    category=EXAMPLE_ENTRYPOINT,
                    evidence="example_or_recipe_directory",
                    package_root=pkg_root,
                )
            continue

        if name == "__main__.py":
            _record(
                best,
                file_path=rel,
                category=CLI_ENTRYPOINT,
                evidence="python_dunder_main_module",
                package_root=pkg_root,
            )
            continue

        if name in _PY_CONFIRMED_NAMES:
            _record(
                best,
                file_path=rel,
                category=CONFIRMED_APP,
                evidence=f"framework_bootstrap_filename:{name}",
                package_root=pkg_root,
            )
            continue

        if f.extension == ".py" and depth <= 3 and f.size_bytes <= 200_000:
            try:
                content = (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
            except OSError:
                content = ""
            if _APP_FACTORY_RE.search(content):
                _record(
                    best,
                    file_path=rel,
                    category=CONFIRMED_APP,
                    evidence="python_app_factory_or_framework_init",
                    package_root=pkg_root,
                )
                continue
            if _IF_MAIN_RE.search(content):
                _record(
                    best,
                    file_path=rel,
                    category=CLI_ENTRYPOINT,
                    evidence="python_if_name_main_guard",
                    package_root=pkg_root,
                )
                continue
            if name in _PY_BOOTSTRAP_NAMES:
                _record(
                    best,
                    file_path=rel,
                    category=PROBABLE_APP,
                    evidence=f"python_bootstrap_filename:{name}",
                    package_root=pkg_root,
                )
                continue
            if depth == 1 and re.search(
                r"from\s+app\s+import\s+create_app|import\s+app\b", content
            ):
                _record(
                    best,
                    file_path=rel,
                    category=PROBABLE_APP,
                    evidence="root_module_imports_app_factory",
                    package_root=pkg_root,
                )
                continue

        if f.extension in {".js", ".ts", ".mjs", ".cjs", ".mts", ".tsx"} and depth <= 3:
            if name in _JS_BOOTSTRAP_NAMES:
                if f.size_bytes <= 200_000:
                    try:
                        content = (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        content = ""
                else:
                    content = ""
                if _APP_FACTORY_RE.search(content):
                    _record(
                        best,
                        file_path=rel,
                        category=CONFIRMED_APP,
                        evidence="js_ts_server_framework_init",
                        package_root=pkg_root,
                    )
                elif depth == 1 or (depth == 2 and parts[0].lower() in _PRIMARY_SRC_DIRS):
                    _record(
                        best,
                        file_path=rel,
                        category=PROBABLE_APP,
                        evidence=f"primary_source_bootstrap:{name}",
                        package_root=pkg_root,
                    )
            elif name in {"page.tsx", "layout.tsx"} and depth <= 4:
                _record(
                    best,
                    file_path=rel,
                    category=PROBABLE_APP,
                    evidence=f"nextjs_app_router_entry:{name}",
                    package_root=pkg_root,
                )

    ordered = sorted(
        best.values(),
        key=lambda c: (c.priority_rank, len(PurePosixPath(c.file_path).parts), c.file_path),
    )
    return ordered


def _explicit_meta_preference(question: str) -> str:
    q = question.lower()
    if any(
        k in q
        for k in (
            "dotfile",
            ".env",
            ".gitignore",
            ".flaskenv",
            ".eslintrc",
            ".github",
            "ci workflow",
            "circleci",
        )
    ):
        return "DOTFILE"
    if any(k in q for k in ("example", "examples", "recipe", "recipes", "demo")):
        return "EXAMPLE"
    if any(k in q for k in ("readme", "documentation", "docs", "license", "changelog")):
        return "DOCS"
    if any(k in q for k in ("test", "tests", "spec")):
        return "TEST"
    return "DEFAULT"


def select_representative_metadata_files(
    *,
    file_line_bounds: Mapping[str, int],
    structural_context: Mapping[str, Any] | None = None,
    question: str = "",
    limit: int = 4,
) -> tuple[list[str], list[str]]:
    """Return (prioritized_entrypoints, representative_citations) without dotfile bias."""
    all_paths = sorted(str(fp) for fp in file_line_bounds)
    pref = _explicit_meta_preference(question)

    structured_eps: list[str] = []
    if structural_context:
        raw_eps = structural_context.get("entrypoints") or []
        for item in raw_eps:
            if isinstance(item, Mapping):
                fp = str(item.get("file_path") or "")
                cat = str(item.get("category") or UNKNOWN_ENTRYPOINT)
                if fp in file_line_bounds and cat not in {TEST_ENTRYPOINT, EXAMPLE_ENTRYPOINT}:
                    structured_eps.append(fp)
            elif isinstance(item, str) and item in file_line_bounds:
                structured_eps.append(item)

    def _score_path(fp: str) -> tuple[int, int, str]:
        p = PurePosixPath(fp)
        parts = [pt.lower() for pt in p.parts]
        name = parts[-1] if parts else ""
        depth = len(parts)
        is_dot = _is_dotfile_or_ci(fp)
        is_ex = _is_example_path(fp)
        is_tst = _is_test_path(fp)
        is_doc = name.endswith(".md") or name in {"license", "license.txt", "license.md"}
        is_code = p.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts"}
        is_primary = bool(parts and parts[0] in _PRIMARY_SRC_DIRS)

        if pref == "DOTFILE" and is_dot:
            return (0, depth, fp)
        if pref == "EXAMPLE" and is_ex:
            return (0, depth, fp)
        if pref == "DOCS" and is_doc:
            return (0, depth, fp)
        if pref == "TEST" and is_tst:
            return (0, depth, fp)

        if fp in structured_eps:
            return (1, structured_eps.index(fp), fp)
        if not is_dot and not is_ex and not is_tst:
            if name in _PY_CONFIRMED_NAMES or name == "__main__.py":
                return (2, depth, fp)
            if name in _PY_BOOTSTRAP_NAMES or name in _JS_BOOTSTRAP_NAMES:
                return (2 if (depth == 1 or is_primary) else 3, depth, fp)
            if is_code and (is_primary or depth == 1):
                return (4, depth, fp)
            if is_code:
                return (5, depth, fp)
            if name in {"package.json", "pyproject.toml", "pipfile", "requirements.txt"}:
                return (6, depth, fp)
            if is_doc:
                return (7, depth, fp)
        if is_ex:
            return (8, depth, fp)
        if is_tst:
            return (9, depth, fp)
        if is_dot:
            return (10, depth, fp)
        return (11, depth, fp)

    ranked = sorted(all_paths, key=_score_path)
    # Build entrypoint list from structured entries or top-ranked code entrypoints
    entrypoints = (
        list(dict.fromkeys(structured_eps))
        if structured_eps
        else [fp for fp in ranked[:8] if _score_path(fp)[0] <= 3]
    )
    return entrypoints, ranked[:limit]
