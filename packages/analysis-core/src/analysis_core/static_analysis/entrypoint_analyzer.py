"""Static repository entry-point discovery and metadata prioritization (Phase F / B5.2)."""

from __future__ import annotations

import ast
import configparser
import json
import re
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from analysis_core.ingestion.indexer import IndexedFile

# Legacy categories (preserved for backward compatibility)
CONFIRMED_APP = "CONFIRMED_APP"
PROBABLE_APP = "PROBABLE_APP"
LIBRARY_EXPORT = "LIBRARY_EXPORT"
CLI_ENTRYPOINT = "CLI_ENTRYPOINT"
TEST_ENTRYPOINT = "TEST_ENTRYPOINT"
EXAMPLE_ENTRYPOINT = "EXAMPLE_ENTRYPOINT"
UNKNOWN_ENTRYPOINT = "UNKNOWN"

# Stage 11B.11.1 refined taxonomy categories
APPLICATION_ENTRYPOINT = "APPLICATION_ENTRYPOINT"
FRAMEWORK_INITIALIZER = "FRAMEWORK_INITIALIZER"
PACKAGE_INITIALIZER = "PACKAGE_INITIALIZER"
DEVELOPMENT_SCRIPT = "DEVELOPMENT_SCRIPT"

_CATEGORY_PRIORITY: dict[str, int] = {
    CONFIRMED_APP: 1,
    APPLICATION_ENTRYPOINT: 1,
    FRAMEWORK_INITIALIZER: 2,
    PROBABLE_APP: 2,
    LIBRARY_EXPORT: 3,
    CLI_ENTRYPOINT: 4,
    PACKAGE_INITIALIZER: 5,
    UNKNOWN_ENTRYPOINT: 6,
    EXAMPLE_ENTRYPOINT: 7,
    DEVELOPMENT_SCRIPT: 8,
    TEST_ENTRYPOINT: 9,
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
_DEV_SCRIPT_DIRS = frozenset(
    {"scripts", "script", "tools", "tool", "hack", "dev", "benchmarks", "benchmark"}
)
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
    start_line: int = 1
    end_line: int = 1
    rationale: str = ""


def _norm_pkg_name(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name.strip()).lower()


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
    for ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        if f"{norm}{ext}" in known_files:
            return f"{norm}{ext}"
    if norm.startswith("dist/") or "/dist/" in norm:
        alt = norm.replace("dist/", "src/", 1)
        for cand in (
            alt,
            re.sub(r"\.(c|m)?js$", ".ts", alt),
            re.sub(r"\.(c|m)?js$", ".js", alt),
        ):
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


def _is_dev_script_path(rel_path: str) -> bool:
    parts = [p.lower() for p in PurePosixPath(rel_path).parts[:-1]]
    return any(p in _DEV_SCRIPT_DIRS for p in parts)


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
    start_line: int = 1,
    end_line: int = 1,
    rationale: str = "",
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
            start_line=start_line,
            end_line=max(start_line, end_line),
            rationale=rationale or evidence,
        )


def _inspect_python_init(repo_root: Path, rel: str) -> tuple[bool, int, int, str]:
    """Return (has_library_exports, start_line, end_line, rationale) via static AST only."""
    try:
        src = (repo_root / rel).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False, 1, 1, "unreadable"
    lines = src.splitlines()
    end_ln = max(1, min(len(lines), 40))
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False, 1, end_ln, "syntax_error_in_init"

    has_all = False
    reexports = 0
    defs = 0
    first_ln = 1
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            for tgt in stmt.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "__all__":
                    has_all = True
                    first_ln = int(stmt.lineno)
        elif isinstance(stmt, ast.ImportFrom) and stmt.level >= 1:
            reexports += 1
            if first_ln == 1:
                first_ln = int(stmt.lineno)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs += 1
            if first_ln == 1:
                first_ln = int(stmt.lineno)

    if has_all:
        return True, first_ln, end_ln, "declares __all__ public library exports"
    if reexports > 0:
        return True, first_ln, end_ln, f"re-exports {reexports} relative module symbol(s)"
    if defs > 0:
        return True, first_ln, end_ln, f"defines {defs} top-level library symbol(s)"
    return False, 1, end_ln, "package initializer without explicit re-exports"


def _scan_package_json(
    repo_root: Path,
    manifest_rel: str,
    known_files: set[str],
    best: dict[str, EntrypointCandidate],
) -> None:
    if (
        _is_example_path(manifest_rel)
        or _is_test_path(manifest_rel)
        or _is_dev_script_path(manifest_rel)
    ):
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
                    rationale=f"Declared as {field_name} in {manifest_rel}",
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
                    rationale=f"Declared in package exports of {manifest_rel}",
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
                rationale=f"Declared as CLI binary in {manifest_rel}",
            )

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
                    rationale=f"Monorepo package root index under {pkg_root}",
                )
                break


def _register_script_targets(
    scripts: Mapping[str, Any],
    *,
    manifest_rel: str,
    base_dir: str,
    pkg_root: str,
    known_files: set[str],
    best: dict[str, EntrypointCandidate],
    source_label: str,
) -> None:
    for script_name, target in list(scripts.items())[:12]:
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
                        evidence=f"{manifest_rel}:{source_label}:{script_name}={target}",
                        package_root=pkg_root,
                        rationale=(
                            f"Console/entry-point script '{script_name}' declared in {manifest_rel}"
                        ),
                    )
                    break


def _scan_pyproject_packaging(
    repo_root: Path,
    manifest_rel: str,
    known_files: set[str],
    best: dict[str, EntrypointCandidate],
    declared_pkg_names: set[str],
    declared_pkg_roots: set[str],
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

    raw_proj = data.get("project")
    proj: dict[str, Any] = raw_proj if isinstance(raw_proj, dict) else {}
    if isinstance(proj.get("name"), str):
        declared_pkg_names.add(_norm_pkg_name(proj["name"]))

    # CLI / GUI scripts & entry-points
    for key in ("scripts", "gui-scripts"):
        blk = proj.get(key)
        if isinstance(blk, dict):
            _register_script_targets(
                blk,
                manifest_rel=manifest_rel,
                base_dir=base_dir,
                pkg_root=pkg_root,
                known_files=known_files,
                best=best,
                source_label=key,
            )
    eps = proj.get("entry-points")
    if isinstance(eps, dict):
        for group_name, grp in eps.items():
            if isinstance(grp, dict):
                _register_script_targets(
                    grp,
                    manifest_rel=manifest_rel,
                    base_dir=base_dir,
                    pkg_root=pkg_root,
                    known_files=known_files,
                    best=best,
                    source_label=f"entry-points.{group_name}",
                )

    # Package discovery roots (setuptools, hatch, flit, poetry)
    raw_tool = data.get("tool")
    tool: dict[str, Any] = raw_tool if isinstance(raw_tool, dict) else {}
    raw_st = tool.get("setuptools")
    st_cfg: dict[str, Any] = raw_st if isinstance(raw_st, dict) else {}
    st_pkg_dir = st_cfg.get("package-dir")
    if isinstance(st_pkg_dir, dict):
        for v in st_pkg_dir.values():
            if isinstance(v, str) and v.strip():
                declared_pkg_roots.add(v.strip("./"))
    st_pkgs = st_cfg.get("packages")
    if isinstance(st_pkgs, list):
        for pkg in st_pkgs:
            if isinstance(pkg, str) and pkg.strip():
                declared_pkg_names.add(_norm_pkg_name(pkg))
    elif isinstance(st_pkgs, dict):
        st_find = st_pkgs.get("find")
        if isinstance(st_find, dict):
            for w in st_find.get("where") or []:
                if isinstance(w, str):
                    declared_pkg_roots.add(w.strip("./"))
    raw_hatch = tool.get("hatch")
    hatch_build = raw_hatch.get("build") if isinstance(raw_hatch, dict) else None
    hatch_targets = hatch_build.get("targets") if isinstance(hatch_build, dict) else None
    hatch_wheel = hatch_targets.get("wheel") if isinstance(hatch_targets, dict) else None
    hatch_pkgs = hatch_wheel.get("packages") if isinstance(hatch_wheel, dict) else None
    if isinstance(hatch_pkgs, list):
        for p in hatch_pkgs:
            if isinstance(p, str):
                declared_pkg_roots.add(p.strip("./"))
                declared_pkg_names.add(_norm_pkg_name(PurePosixPath(p).name))
    raw_flit = tool.get("flit")
    flit_module = raw_flit.get("module") if isinstance(raw_flit, dict) else None
    flit_mod = flit_module.get("name") if isinstance(flit_module, dict) else None
    if isinstance(flit_mod, str):
        declared_pkg_names.add(_norm_pkg_name(flit_mod))
    raw_poetry = tool.get("poetry")
    poetry: dict[str, Any] = raw_poetry if isinstance(raw_poetry, dict) else {}
    if isinstance(poetry.get("name"), str):
        declared_pkg_names.add(_norm_pkg_name(poetry["name"]))
    if isinstance(poetry.get("scripts"), dict):
        _register_script_targets(
            poetry["scripts"],
            manifest_rel=manifest_rel,
            base_dir=base_dir,
            pkg_root=pkg_root,
            known_files=known_files,
            best=best,
            source_label="poetry.scripts",
        )
    for pk in poetry.get("packages") or []:
        if isinstance(pk, dict) and isinstance(pk.get("include"), str):
            declared_pkg_names.add(_norm_pkg_name(pk["include"]))
            if isinstance(pk.get("from"), str):
                declared_pkg_roots.add(pk["from"].strip("./"))


def _scan_setup_cfg(
    repo_root: Path,
    manifest_rel: str,
    known_files: set[str],
    best: dict[str, EntrypointCandidate],
    declared_pkg_names: set[str],
    declared_pkg_roots: set[str],
) -> None:
    parser = configparser.ConfigParser()
    try:
        parser.read_string((repo_root / manifest_rel).read_text(encoding="utf-8", errors="ignore"))
    except (OSError, configparser.Error):
        return
    base_dir = PurePosixPath(manifest_rel).parent.as_posix()
    base_dir = "" if base_dir == "." else base_dir
    pkg_root = base_dir or "."

    if parser.has_option("metadata", "name"):
        declared_pkg_names.add(_norm_pkg_name(parser.get("metadata", "name")))
    if parser.has_option("options", "package_dir"):
        for line in parser.get("options", "package_dir").splitlines():
            if "=" in line:
                _, rhs = line.split("=", 1)
                declared_pkg_roots.add(rhs.strip().strip("./"))
    if parser.has_option("options.entry_points", "console_scripts"):
        scripts: dict[str, str] = {}
        for line in parser.get("options.entry_points", "console_scripts").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                scripts[k.strip()] = v.strip()
        _register_script_targets(
            scripts,
            manifest_rel=manifest_rel,
            base_dir=base_dir,
            pkg_root=pkg_root,
            known_files=known_files,
            best=best,
            source_label="console_scripts",
        )


def _scan_setup_py_static(
    repo_root: Path,
    manifest_rel: str,
    declared_pkg_names: set[str],
    declared_pkg_roots: set[str],
) -> None:
    """Extract literal setup(...) declarations strictly via ast.parse (NEVER executes code!)."""
    try:
        tree = ast.parse((repo_root / manifest_rel).read_text(encoding="utf-8", errors="ignore"))
    except (OSError, SyntaxError):
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func_name = (
            node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
        )
        if func_name != "setup":
            continue
        for kw in node.keywords:
            if (
                kw.arg == "name"
                and isinstance(kw.value, ast.Constant)
                and isinstance(kw.value.value, str)
            ):
                declared_pkg_names.add(_norm_pkg_name(kw.value.value))
            elif kw.arg == "py_modules" and isinstance(kw.value, (ast.List, ast.Tuple)):
                for el in kw.value.elts:
                    if isinstance(el, ast.Constant) and isinstance(el.value, str):
                        declared_pkg_names.add(_norm_pkg_name(el.value))
            elif kw.arg == "package_dir" and isinstance(kw.value, ast.Dict):
                for val in kw.value.values:
                    if isinstance(val, ast.Constant) and isinstance(val.value, str):
                        declared_pkg_roots.add(val.value.strip("./"))
            elif kw.arg == "packages" and isinstance(kw.value, (ast.List, ast.Tuple)):
                for el in kw.value.elts:
                    if isinstance(el, ast.Constant) and isinstance(el.value, str):
                        declared_pkg_names.add(_norm_pkg_name(el.value.split(".", 1)[0]))


def detect_repository_entrypoints(
    *,
    repo_root: Path,
    indexed_files: Sequence[IndexedFile],
) -> list[EntrypointCandidate]:
    """Discover and classify app, CLI, library, namespace, test, example, and script entries."""
    active_files = [f for f in indexed_files if not f.is_ignored and not f.is_binary]
    known_files = {f.path for f in active_files}
    best: dict[str, EntrypointCandidate] = {}
    declared_pkg_names: set[str] = set()
    declared_pkg_roots: set[str] = set()

    for f in active_files:
        name = PurePosixPath(f.path).name.lower()
        if name == "package.json":
            _scan_package_json(repo_root, f.path, known_files, best)
        elif name == "pyproject.toml":
            _scan_pyproject_packaging(
                repo_root, f.path, known_files, best, declared_pkg_names, declared_pkg_roots
            )
        elif name == "setup.cfg":
            _scan_setup_cfg(
                repo_root, f.path, known_files, best, declared_pkg_names, declared_pkg_roots
            )
        elif name == "setup.py":
            _scan_setup_py_static(repo_root, f.path, declared_pkg_names, declared_pkg_roots)

    # Track namespace packages (src/<pkg>/*.py without __init__.py)
    init_dirs: set[str] = {
        PurePosixPath(f.path).parent.as_posix()
        for f in active_files
        if PurePosixPath(f.path).name == "__init__.py"
    }
    seen_ns_dirs: set[str] = set()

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

        if _is_dev_script_path(rel):
            if f.extension in {".py", ".js", ".ts", ".sh"}:
                _record(
                    best,
                    file_path=rel,
                    category=DEVELOPMENT_SCRIPT,
                    evidence="scripts_or_tools_utility_directory",
                    package_root=pkg_root,
                    rationale="Maintenance/dev script; deprioritized below package/app entries",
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

        if name == "__init__.py" and f.extension == ".py" and depth in {2, 3}:
            # Exclude docs/ or migration directories
            if any(p.lower() in {"docs", "docs_src", "migrations", "alembic"} for p in parts[:-1]):
                continue
            parent_name = parts[-2]
            in_src_layout = parts[0] == "src" and depth == 3
            matches_declared = (
                _norm_pkg_name(parent_name) in declared_pkg_names
                or PurePosixPath(rel).parent.as_posix() in declared_pkg_roots
                or (in_src_layout and "src" in declared_pkg_roots)
            )
            has_exports, s_ln, e_ln, rat = _inspect_python_init(repo_root, rel)
            # Check for Flask/FastAPI app factory inside __init__.py first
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
                    package_root=PurePosixPath(rel).parent.as_posix(),
                    start_line=1,
                    end_line=e_ln,
                    rationale="Defines app factory or framework instance in __init__.py",
                )
            elif has_exports or matches_declared or in_src_layout:
                _record(
                    best,
                    file_path=rel,
                    category=LIBRARY_EXPORT,
                    evidence=(
                        "python_package_library_export:"
                        f"{'src_layout' if in_src_layout else 'flat_layout'}"
                    ),
                    package_root=PurePosixPath(rel).parent.as_posix(),
                    start_line=s_ln,
                    end_line=e_ln,
                    rationale=f"Importable Python library package ({rat})",
                )
            else:
                _record(
                    best,
                    file_path=rel,
                    category=PACKAGE_INITIALIZER,
                    evidence="python_package_initializer",
                    package_root=PurePosixPath(rel).parent.as_posix(),
                    start_line=1,
                    end_line=e_ln,
                    rationale=rat,
                )
            continue

        # Namespace package module under src/<pkg>/*.py without __init__.py
        if f.extension == ".py" and depth == 3 and parts[0] == "src" and rel not in best:
            parent_dir = PurePosixPath(rel).parent.as_posix()
            if parent_dir not in init_dirs and parent_dir not in seen_ns_dirs:
                seen_ns_dirs.add(parent_dir)
                _record(
                    best,
                    file_path=rel,
                    category=LIBRARY_EXPORT,
                    evidence="python_namespace_package_src_layout",
                    package_root=parent_dir,
                    rationale="Module inside PEP 420 namespace package under src/",
                )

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
        for k in ("dotfile", ".env", ".gitignore", ".flaskenv", ".eslintrc", ".github", "circleci")
    ):
        return "DOTFILE"
    if any(k in q for k in ("script", "scripts", "tooling", "maintenance")):
        return "SCRIPT"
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
    """Return (prioritized_entrypoints, representative_citations) favoring apps/libs."""
    all_paths = sorted(str(fp) for fp in file_line_bounds)
    pref = _explicit_meta_preference(question)

    structured_eps: list[str] = []
    if structural_context:
        raw_eps = structural_context.get("entrypoints") or []
        for item in raw_eps:
            if isinstance(item, Mapping):
                fp = str(item.get("file_path") or "")
                cat = str(item.get("category") or UNKNOWN_ENTRYPOINT)
                if fp in file_line_bounds and cat not in {
                    TEST_ENTRYPOINT,
                    EXAMPLE_ENTRYPOINT,
                    DEVELOPMENT_SCRIPT,
                }:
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
        is_scr = _is_dev_script_path(fp)
        is_doc = name.endswith(".md") or name in {"license", "license.txt", "license.md"}
        is_code = p.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts"}
        is_primary = bool(parts and parts[0] in _PRIMARY_SRC_DIRS)

        if pref == "DOTFILE" and is_dot:
            return (0, depth, fp)
        if pref == "SCRIPT" and is_scr:
            return (0, depth, fp)
        if pref == "EXAMPLE" and is_ex:
            return (0, depth, fp)
        if pref == "DOCS" and is_doc:
            return (0, depth, fp)
        if pref == "TEST" and is_tst:
            return (0, depth, fp)

        if fp in structured_eps:
            return (1, structured_eps.index(fp), fp)
        if not is_dot and not is_ex and not is_tst and not is_scr:
            if name in _PY_CONFIRMED_NAMES or name == "__main__.py":
                return (2, depth, fp)
            if name == "__init__.py" and depth in {2, 3}:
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
        if is_scr:
            return (9, depth, fp)
        if is_tst:
            return (10, depth, fp)
        if is_dot:
            return (11, depth, fp)
        return (12, depth, fp)

    ranked = sorted(all_paths, key=_score_path)
    entrypoints = (
        list(dict.fromkeys(structured_eps))
        if structured_eps
        else [fp for fp in ranked[:8] if _score_path(fp)[0] <= 3]
    )
    return entrypoints, ranked[:limit]
