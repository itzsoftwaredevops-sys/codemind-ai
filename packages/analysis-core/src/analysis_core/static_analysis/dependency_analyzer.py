"""External manifest dependency extraction and NetworkX internal dependency graph."""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import networkx as nx
from language_adapters.models import FileParseResult

from analysis_core.ingestion.indexer import IndexedFile

_EXACT_VERSION_RE = re.compile(r"^==\s*([0-9][A-Za-z0-9._+\-]*)$")
_DEV_GROUP_HINTS: frozenset[str] = frozenset(
    {"dev", "develop", "test", "tests", "testing", "lint", "typing", "typecheck", "docs", "doc"}
)
_PEP503_NORM_RE = re.compile(r"[-_.]+")


@dataclass(frozen=True)
class DeclaredDependency:
    """External package declared in a repository manifest or resolved in a lockfile."""

    ecosystem: str
    name: str
    version_spec: str
    dependency_type: str
    manifest_path: str
    is_unused_candidate: bool = False
    canonical_name: str = ""
    resolved_version: str | None = None
    category: str = "RUNTIME"
    is_direct: bool | None = True
    source_manifests: tuple[str, ...] = ()
    dependency_group: str | None = None


@dataclass(frozen=True)
class InternalDependencyEdge:
    """Resolved internal module-to-module import edge with exact source evidence."""

    source_file: str
    target_file: str
    import_spec: str
    line_number: int
    evidence_source: str


@dataclass(frozen=True)
class ModuleCoupling:
    """Coupling metrics for a repository module computed from the NetworkX DiGraph."""

    file_path: str
    fan_in: int
    fan_out: int
    instability: float


@dataclass
class DependencyAnalysisResult:
    """Complete external + internal dependency analysis output."""

    declared_dependencies: list[DeclaredDependency] = field(default_factory=list)
    internal_edges: list[InternalDependencyEdge] = field(default_factory=list)
    circular_dependencies: list[list[str]] = field(default_factory=list)
    coupling_metrics: list[ModuleCoupling] = field(default_factory=list)
    max_dependency_depth: int = 0
    total_nodes: int = 0
    parsing_limitations: list[str] = field(default_factory=list)


def canonicalize_package_name(name: str, ecosystem: str) -> str:
    """Normalize package identifiers using ecosystem-canonical rules (PEP 503 for PyPI)."""
    cleaned = name.strip()
    if ecosystem == "PyPI":
        return _PEP503_NORM_RE.sub("-", cleaned).lower()
    return cleaned.lower()


def _exact_resolved_version(spec: str) -> str | None:
    """Return exact version ONLY when pinned without range/wildcard; never infer from ranges."""
    clean = spec.strip()
    match = _EXACT_VERSION_RE.match(clean)
    if not match:
        return None
    ver = match.group(1)
    if "*" in ver:
        return None
    return ver


def _make_dep(
    *,
    ecosystem: str,
    name: str,
    version_spec: str,
    dependency_type: str,
    manifest_path: str,
    category: str,
    is_direct: bool | None,
    resolved_version: str | None = None,
    source_manifests: tuple[str, ...] | None = None,
    dependency_group: str | None = None,
) -> DeclaredDependency:
    canon = canonicalize_package_name(name, ecosystem)
    resolved = (
        resolved_version if resolved_version is not None else _exact_resolved_version(version_spec)
    )
    return DeclaredDependency(
        ecosystem=ecosystem,
        name=name.strip(),
        version_spec=version_spec.strip() or "*",
        dependency_type=dependency_type,
        manifest_path=manifest_path,
        is_unused_candidate=False,
        canonical_name=canon,
        resolved_version=resolved,
        category=category,
        is_direct=is_direct,
        source_manifests=source_manifests if source_manifests is not None else (manifest_path,),
        dependency_group=dependency_group,
    )


def _extract_package_json_deps(
    repo_root: Path, rel_path: str, limitations: list[str]
) -> list[DeclaredDependency]:
    try:
        data = json.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        limitations.append(f"{rel_path}: failed to parse JSON ({type(exc).__name__})")
        return []
    if not isinstance(data, dict):
        limitations.append(f"{rel_path}: expected JSON object root")
        return []

    deps: list[DeclaredDependency] = []
    for section, dep_type, cat in (
        ("dependencies", "DIRECT", "RUNTIME"),
        ("devDependencies", "DEV", "DEV"),
    ):
        block = data.get(section)
        if isinstance(block, dict):
            for name, ver in block.items():
                if not isinstance(ver, str):
                    limitations.append(f"{rel_path}: non-string version for {name}")
                    continue
                deps.append(
                    _make_dep(
                        ecosystem="npm",
                        name=str(name),
                        version_spec=ver,
                        dependency_type=dep_type,
                        manifest_path=rel_path,
                        category=cat,
                        is_direct=True,
                        resolved_version=None,
                    )
                )
    return deps


def _split_req_spec(raw_spec: str) -> tuple[str, str]:
    clean = raw_spec.split(";", 1)[0].split("--hash", 1)[0].strip()
    match = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?(.*)$", clean)
    if not match:
        return clean, "*"
    ver = match.group(2).strip()
    # Strip trailing pip continuation markers / whitespace
    ver = re.sub(r"\s+", " ", ver).strip()
    return match.group(1), ver or "*"


def _classify_optional_group(group_name: str) -> tuple[str, str]:
    low = group_name.strip().lower()
    if any(low == h or low.startswith(f"{h}-") or low.endswith(f"-{h}") for h in _DEV_GROUP_HINTS):
        return "DEV", "DEV"
    return "OPTIONAL", "EXTRAS"


def _poetry_spec_to_str(val: Any) -> str | None:
    if isinstance(val, str):
        return val
    if isinstance(val, dict):
        if "version" in val and isinstance(val["version"], str):
            return val["version"]
        if "path" in val or "git" in val or "url" in val:
            return None
        return "*"
    if isinstance(val, list):
        versions = [
            str(item.get("version"))
            for item in val
            if isinstance(item, dict) and item.get("version")
        ]
        return " || ".join(versions) if versions else "*"
    return None


def _extract_pyproject_deps(
    repo_root: Path, rel_path: str, limitations: list[str]
) -> list[DeclaredDependency]:
    try:
        data = tomllib.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        limitations.append(f"{rel_path}: failed to parse TOML ({type(exc).__name__})")
        return []

    deps: list[DeclaredDependency] = []
    # PEP 621 [project].dependencies
    proj_deps = data.get("project", {}).get("dependencies")
    if isinstance(proj_deps, list):
        for raw in proj_deps:
            if not isinstance(raw, str):
                limitations.append(f"{rel_path}: skipped non-string PEP 621 dependency entry")
                continue
            name, ver = _split_req_spec(raw)
            if name:
                deps.append(
                    _make_dep(
                        ecosystem="PyPI",
                        name=name,
                        version_spec=ver,
                        dependency_type="DIRECT",
                        manifest_path=rel_path,
                        category="RUNTIME",
                        is_direct=True,
                    )
                )

    # PEP 621 [project.optional-dependencies]
    opt_deps = data.get("project", {}).get("optional-dependencies")
    if isinstance(opt_deps, dict):
        for group_name, group_items in opt_deps.items():
            if not isinstance(group_items, list):
                continue
            dep_type, category = _classify_optional_group(str(group_name))
            for raw in group_items:
                if not isinstance(raw, str):
                    continue
                name, ver = _split_req_spec(raw)
                if name:
                    deps.append(
                        _make_dep(
                            ecosystem="PyPI",
                            name=name,
                            version_spec=ver,
                            dependency_type=dep_type,
                            manifest_path=rel_path,
                            category=category,
                            is_direct=True,
                        )
                    )

    # PEP 735 [dependency-groups] with recursive include-group, cycle & conflict detection
    dep_groups = data.get("dependency-groups")
    if isinstance(dep_groups, dict):
        norm_groups: dict[str, tuple[str, Any]] = {
            canonicalize_package_name(str(k), "PyPI"): (str(k), v) for k, v in dep_groups.items()
        }
        dev_group_extra = {"build", "gha", "pre-commit", "github-actions", "ci"}

        def _classify_pep735_group(group_norm: str) -> tuple[str, str]:
            parts = set(group_norm.split("-"))
            if (
                group_norm in _DEV_GROUP_HINTS
                or group_norm in dev_group_extra
                or bool(parts & (_DEV_GROUP_HINTS | dev_group_extra))
            ):
                return "DEV", "DEV"
            return "OPTIONAL", "DEPENDENCY_GROUP"

        def _resolve_pep735(g_norm: str, visiting: tuple[str, ...]) -> list[tuple[str, str, str]]:
            if g_norm not in norm_groups:
                limitations.append(
                    f"{rel_path}: PEP 735 include-group references missing group '{g_norm}'"
                )
                return []
            if g_norm in visiting:
                cycle = " -> ".join((*visiting, g_norm))
                limitations.append(f"{rel_path}: circular PEP 735 group inclusion ({cycle})")
                return []
            orig_name, items = norm_groups[g_norm]
            if not isinstance(items, list):
                limitations.append(f"{rel_path}: PEP 735 group '{orig_name}' must be a list")
                return []
            out: list[tuple[str, str, str]] = []
            for entry in items:
                if isinstance(entry, str):
                    pkg_name, ver_spec = _split_req_spec(entry)
                    if pkg_name:
                        out.append((orig_name, pkg_name, ver_spec))
                elif isinstance(entry, dict):
                    if list(entry.keys()) == ["include-group"] and isinstance(
                        entry["include-group"], str
                    ):
                        inc_norm = canonicalize_package_name(entry["include-group"], "PyPI")
                        out.extend(_resolve_pep735(inc_norm, (*visiting, g_norm)))
                    else:
                        limitations.append(
                            f"{rel_path}: unsupported PEP 735 entry in group '{orig_name}'"
                        )
                else:
                    limitations.append(
                        f"{rel_path}: invalid PEP 735 entry type in group '{orig_name}'"
                    )
            return out

        seen_specs_by_pkg: dict[str, set[str]] = {}
        for g_norm, (orig_name, _) in norm_groups.items():
            dep_type, category = _classify_pep735_group(g_norm)
            resolved_items = _resolve_pep735(g_norm, ())
            for src_group, pkg_name, ver_spec in resolved_items:
                canon_pkg = canonicalize_package_name(pkg_name, "PyPI")
                prior = seen_specs_by_pkg.setdefault(canon_pkg, set())
                if prior and ver_spec not in prior and "*" not in prior and ver_spec != "*":
                    limitations.append(
                        f"{rel_path}: conflicting PEP 735 constraints for '{pkg_name}': "
                        f"{sorted(prior | {ver_spec})}"
                    )
                prior.add(ver_spec)
                # NEVER mark PEP 735 dependency groups as production DIRECT/RUNTIME!
                deps.append(
                    _make_dep(
                        ecosystem="PyPI",
                        name=pkg_name,
                        version_spec=ver_spec,
                        dependency_type=dep_type,
                        manifest_path=rel_path,
                        category=category,
                        is_direct=True,
                        dependency_group=(
                            orig_name if src_group == orig_name else f"{orig_name}<-{src_group}"
                        ),
                    )
                )

    # Poetry [tool.poetry.dependencies] & groups
    poetry = data.get("tool", {}).get("poetry")
    if isinstance(poetry, dict):
        p_deps = poetry.get("dependencies")
        if isinstance(p_deps, dict):
            for name, raw_val in p_deps.items():
                if str(name).lower() == "python":
                    continue
                spec = _poetry_spec_to_str(raw_val)
                if spec is None:
                    limitations.append(f"{rel_path}: skipped VCS/path Poetry dependency '{name}'")
                    continue
                is_opt = isinstance(raw_val, dict) and bool(raw_val.get("optional"))
                deps.append(
                    _make_dep(
                        ecosystem="PyPI",
                        name=str(name),
                        version_spec=spec,
                        dependency_type="OPTIONAL" if is_opt else "DIRECT",
                        manifest_path=rel_path,
                        category="OPTIONAL" if is_opt else "RUNTIME",
                        is_direct=True,
                    )
                )

        p_dev = poetry.get("dev-dependencies")
        if isinstance(p_dev, dict):
            for name, raw_val in p_dev.items():
                spec = _poetry_spec_to_str(raw_val)
                if spec is None:
                    limitations.append(
                        f"{rel_path}: skipped VCS/path Poetry dev dependency '{name}'"
                    )
                    continue
                deps.append(
                    _make_dep(
                        ecosystem="PyPI",
                        name=str(name),
                        version_spec=spec,
                        dependency_type="DEV",
                        manifest_path=rel_path,
                        category="DEV",
                        is_direct=True,
                    )
                )

        p_groups = poetry.get("group")
        if isinstance(p_groups, dict):
            for gname, gcfg in p_groups.items():
                if not isinstance(gcfg, dict):
                    continue
                g_deps = gcfg.get("dependencies")
                if not isinstance(g_deps, dict):
                    continue
                dep_type, category = _classify_optional_group(str(gname))
                for name, raw_val in g_deps.items():
                    spec = _poetry_spec_to_str(raw_val)
                    if spec is None:
                        limitations.append(
                            f"{rel_path}: skipped VCS/path Poetry group '{gname}' dep '{name}'"
                        )
                        continue
                    deps.append(
                        _make_dep(
                            ecosystem="PyPI",
                            name=str(name),
                            version_spec=spec,
                            dependency_type=dep_type,
                            manifest_path=rel_path,
                            category=category,
                            is_direct=True,
                        )
                    )
    return deps


def _extract_requirements_deps(
    repo_root: Path, rel_path: str, limitations: list[str]
) -> list[DeclaredDependency]:
    try:
        lines = (repo_root / rel_path).read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError as exc:
        limitations.append(f"{rel_path}: failed to read requirements ({type(exc).__name__})")
        return []

    fname_low = PurePosixPath(rel_path).name.lower()
    is_dev = any(tok in fname_low for tok in ("dev", "test", "lint", "doc"))
    dep_type = "DEV" if is_dev else "DIRECT"
    category = "DEV" if is_dev else "RUNTIME"
    deps: list[DeclaredDependency] = []

    for line in lines:
        clean = line.split("#", 1)[0].strip()
        if not clean:
            continue
        if clean.startswith(("-r ", "--requirement ", "-c ", "--constraint ")):
            # Recorded as a static include note; target files are indexed separately.
            limitations.append(
                f"{rel_path}: include/constraint directive '{clean}' not recursively expanded"
            )
            continue
        if clean.startswith(("-", "git+", "http://", "https://", "hg+", "svn+", "bzr+")):
            limitations.append(f"{rel_path}: skipped unsupported entry '{clean[:80]}'")
            continue
        name, ver = _split_req_spec(clean)
        if name:
            deps.append(
                _make_dep(
                    ecosystem="PyPI",
                    name=name,
                    version_spec=ver,
                    dependency_type=dep_type,
                    manifest_path=rel_path,
                    category=category,
                    is_direct=True,
                )
            )
    return deps


def _extract_pipfile_deps(
    repo_root: Path, rel_path: str, limitations: list[str]
) -> list[DeclaredDependency]:
    try:
        data = tomllib.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        limitations.append(f"{rel_path}: failed to parse Pipfile TOML ({type(exc).__name__})")
        return []

    deps: list[DeclaredDependency] = []
    for section, dep_type, category in (
        ("packages", "DIRECT", "RUNTIME"),
        ("dev-packages", "DEV", "DEV"),
    ):
        block = data.get(section)
        if not isinstance(block, dict):
            continue
        for name, raw_val in block.items():
            spec: str | None
            if isinstance(raw_val, str):
                spec = raw_val
            elif isinstance(raw_val, dict):
                if "version" in raw_val and isinstance(raw_val["version"], str):
                    spec = raw_val["version"]
                elif "path" in raw_val or "git" in raw_val or "file" in raw_val:
                    limitations.append(f"{rel_path}: skipped VCS/path Pipfile entry '{name}'")
                    spec = None
                else:
                    spec = "*"
            else:
                spec = None
            if spec is None:
                continue
            # Strip optional extras syntax in key name e.g. requests[socks]
            pkg_name = re.sub(r"\[.*\]$", "", str(name)).strip()
            if pkg_name:
                deps.append(
                    _make_dep(
                        ecosystem="PyPI",
                        name=pkg_name,
                        version_spec=spec,
                        dependency_type=dep_type,
                        manifest_path=rel_path,
                        category=category,
                        is_direct=True,
                    )
                )
    return deps


def _extract_pipfile_lock_deps(
    repo_root: Path, rel_path: str, limitations: list[str]
) -> list[DeclaredDependency]:
    try:
        data = json.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        limitations.append(f"{rel_path}: failed to parse Pipfile.lock JSON ({type(exc).__name__})")
        return []
    if not isinstance(data, dict):
        limitations.append(f"{rel_path}: expected JSON object root")
        return []

    deps: list[DeclaredDependency] = []
    for section, category in (("default", "RUNTIME"), ("develop", "DEV")):
        block = data.get(section)
        if not isinstance(block, dict):
            continue
        for name, entry in block.items():
            if not isinstance(entry, dict):
                continue
            raw_ver = entry.get("version")
            if not isinstance(raw_ver, str):
                limitations.append(
                    f"{rel_path}: skipped lockfile entry '{name}' without pinned version"
                )
                continue
            resolved = _exact_resolved_version(raw_ver)
            # Lockfile alone does not prove directness — mark TRANSITIVE until merged.
            deps.append(
                _make_dep(
                    ecosystem="PyPI",
                    name=str(name),
                    version_spec=raw_ver,
                    dependency_type="TRANSITIVE",
                    manifest_path=rel_path,
                    category="TRANSITIVE" if category == "RUNTIME" else "TRANSITIVE",
                    is_direct=False,
                    resolved_version=resolved,
                )
            )
    return deps


def _extract_poetry_lock_deps(
    repo_root: Path, rel_path: str, limitations: list[str]
) -> list[DeclaredDependency]:
    try:
        data = tomllib.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        limitations.append(f"{rel_path}: failed to parse poetry.lock TOML ({type(exc).__name__})")
        return []
    pkgs = data.get("package")
    if not isinstance(pkgs, list):
        return []

    deps: list[DeclaredDependency] = []
    for pkg in pkgs:
        if not isinstance(pkg, dict):
            continue
        name = pkg.get("name")
        version = pkg.get("version")
        if not isinstance(name, str) or not isinstance(version, str):
            continue
        deps.append(
            _make_dep(
                ecosystem="PyPI",
                name=name,
                version_spec=f"=={version}",
                dependency_type="TRANSITIVE",
                manifest_path=rel_path,
                category="TRANSITIVE",
                is_direct=False,
                resolved_version=version,
            )
        )
    return deps


def _extract_uv_lock_deps(
    repo_root: Path, rel_path: str, limitations: list[str]
) -> list[DeclaredDependency]:
    try:
        data = tomllib.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        limitations.append(f"{rel_path}: failed to parse uv.lock TOML ({type(exc).__name__})")
        return []
    pkgs = data.get("package")
    if not isinstance(pkgs, list):
        return []

    limitations.append(
        f"{rel_path}: uv.lock parsed statically for pinned package versions; "
        "workspace editable sources and conditional markers are not fully resolved"
    )
    deps: list[DeclaredDependency] = []
    for pkg in pkgs:
        if not isinstance(pkg, dict):
            continue
        name = pkg.get("name")
        version = pkg.get("version")
        source = pkg.get("source")
        if isinstance(source, dict) and ("virtual" in source or "editable" in source):
            continue
        if not isinstance(name, str) or not isinstance(version, str):
            continue
        deps.append(
            _make_dep(
                ecosystem="PyPI",
                name=name,
                version_spec=f"=={version}",
                dependency_type="TRANSITIVE",
                manifest_path=rel_path,
                category="TRANSITIVE",
                is_direct=False,
                resolved_version=version,
            )
        )
    return deps


def _scope_dir(manifest_path: str) -> str:
    parent = PurePosixPath(manifest_path).parent.as_posix()
    # requirements/*.txt shares scope with project root directory
    if parent == "requirements":
        return "."
    if parent.endswith("/requirements"):
        return parent.rsplit("/requirements", 1)[0] or "."
    return parent or "."


def _deduplicate_dependencies(
    raw_declared: list[DeclaredDependency],
) -> list[DeclaredDependency]:
    """Deduplicate within (scope_dir, ecosystem, canonical_name) while preserving provenance."""
    merged: dict[tuple[str, str, str], DeclaredDependency] = {}
    type_rank = {"DIRECT": 1, "DEV": 2, "OPTIONAL": 3, "TRANSITIVE": 4}

    for dep in raw_declared:
        canon = dep.canonical_name or canonicalize_package_name(dep.name, dep.ecosystem)
        key = (_scope_dir(dep.manifest_path), dep.ecosystem, canon)
        existing = merged.get(key)
        if existing is None:
            merged[key] = dep
            continue

        combined_sources = tuple(dict.fromkeys((*existing.source_manifests, *dep.source_manifests)))
        existing_rank = type_rank.get(existing.dependency_type, 9)
        cand_rank = type_rank.get(dep.dependency_type, 9)
        # Prefer direct manifest entry over transitive lockfile entry; keep resolved version.
        if cand_rank < existing_rank:
            primary, secondary = dep, existing
        else:
            primary, secondary = existing, dep

        resolved = primary.resolved_version or secondary.resolved_version
        merged[key] = DeclaredDependency(
            ecosystem=primary.ecosystem,
            name=primary.name,
            version_spec=primary.version_spec,
            dependency_type=primary.dependency_type,
            manifest_path=primary.manifest_path,
            is_unused_candidate=primary.is_unused_candidate,
            canonical_name=canon,
            resolved_version=resolved,
            category=primary.category,
            is_direct=primary.is_direct,
            source_manifests=combined_sources,
            dependency_group=primary.dependency_group or secondary.dependency_group,
        )

    return list(merged.values())


def _normalize_pkg_key(name: str) -> str:
    return name.strip().lower().replace("-", "_")


def _resolve_python_import(
    source_file: str,
    import_spec: str,
    is_relative: bool,
    all_files: set[str],
    py_roots: list[str],
) -> str | None:
    if is_relative:
        leading_dots = len(import_spec) - len(import_spec.lstrip("."))
        remainder = import_spec.lstrip(".")
        base_dir = PurePosixPath(source_file).parent
        for _ in range(max(leading_dots - 1, 0)):
            base_dir = base_dir.parent
        rel_parts = [p for p in remainder.split(".") if p]
        candidate_base = (
            base_dir.joinpath(*rel_parts).as_posix() if rel_parts else base_dir.as_posix()
        )
        for suffix in (".py", "/__init__.py"):
            cand = f"{candidate_base}{suffix}".lstrip("./")
            if cand in all_files:
                return cand
        return None

    parts = import_spec.split(".")
    for root in py_roots:
        prefix = f"{root}/" if root else ""
        joined = "/".join(parts)
        for suffix in (".py", "/__init__.py"):
            cand = f"{prefix}{joined}{suffix}"
            if cand in all_files:
                return cand
    return None


def _resolve_js_ts_import(
    source_file: str,
    import_spec: str,
    all_files: set[str],
) -> str | None:
    candidates_base: list[str] = []
    if import_spec.startswith("."):
        base_dir = PurePosixPath(source_file).parent
        resolved = PurePosixPath(
            *(_collapse_parts(base_dir.parts + PurePosixPath(import_spec).parts))
        ).as_posix()
        candidates_base.append(resolved)
    elif import_spec.startswith("@/"):
        sub = import_spec.removeprefix("@/")
        candidates_base.append(f"src/{sub}")
        candidates_base.append(sub)
        src_dir_match = re.match(r"^(apps/[^/]+|packages/[^/]+)/", source_file)
        if src_dir_match:
            candidates_base.append(f"{src_dir_match.group(1)}/src/{sub}")
            candidates_base.append(f"{src_dir_match.group(1)}/{sub}")

    for base in candidates_base:
        if base in all_files:
            return base
        for ext in (".ts", ".tsx", ".js", ".jsx", ".mts", ".mjs"):
            if f"{base}{ext}" in all_files:
                return f"{base}{ext}"
        for idx in ("/index.ts", "/index.tsx", "/index.js", "/index.jsx"):
            if f"{base}{idx}" in all_files:
                return f"{base}{idx}"
    return None


def _collapse_parts(parts: tuple[str, ...]) -> list[str]:
    stack: list[str] = []
    for p in parts:
        if p in ("", "."):
            continue
        if p == "..":
            if stack:
                stack.pop()
        else:
            stack.append(p)
    return stack


def analyze_dependencies(
    *,
    repo_root: Path,
    indexed_files: list[IndexedFile],
    parse_results: list[FileParseResult],
) -> DependencyAnalysisResult:
    """Extract manifest/lockfile dependencies and build a NetworkX internal import graph."""
    raw_declared: list[DeclaredDependency] = []
    limitations: list[str] = []
    for f in indexed_files:
        if not f.is_manifest:
            continue
        p = PurePosixPath(f.path)
        fname = p.name.lower()
        parts_lower = [pt.lower() for pt in p.parts[:-1]]
        if fname == "package.json":
            raw_declared.extend(_extract_package_json_deps(repo_root, f.path, limitations))
        elif fname == "pyproject.toml":
            raw_declared.extend(_extract_pyproject_deps(repo_root, f.path, limitations))
        elif fname == "pipfile":
            raw_declared.extend(_extract_pipfile_deps(repo_root, f.path, limitations))
        elif fname == "pipfile.lock":
            raw_declared.extend(_extract_pipfile_lock_deps(repo_root, f.path, limitations))
        elif fname == "poetry.lock":
            raw_declared.extend(_extract_poetry_lock_deps(repo_root, f.path, limitations))
        elif fname == "uv.lock":
            raw_declared.extend(_extract_uv_lock_deps(repo_root, f.path, limitations))
        elif (fname.startswith("requirements") and fname.endswith(".txt")) or (
            fname.endswith(".txt") and "requirements" in parts_lower
        ):
            raw_declared.extend(_extract_requirements_deps(repo_root, f.path, limitations))

    deduped = _deduplicate_dependencies(raw_declared)

    all_file_paths = {f.path for f in indexed_files if not f.is_ignored}
    py_roots = [""]
    for path in all_file_paths:
        if path.endswith("/src") or "/src/" in path:
            prefix = path.split("/src/", 1)[0] + "/src"
            if prefix not in py_roots:
                py_roots.append(prefix)
    if any(p.startswith("src/") for p in all_file_paths) and "src" not in py_roots:
        py_roots.append("src")

    graph = nx.DiGraph()
    for parsed in parse_results:
        graph.add_node(parsed.file_path)

    internal_edges: list[InternalDependencyEdge] = []
    seen_edges: set[tuple[str, str, int]] = set()
    imported_external_keys: set[str] = set()

    for parsed in parse_results:
        for imp in parsed.imports:
            target: str | None = None
            if parsed.language == "Python":
                target = _resolve_python_import(
                    parsed.file_path,
                    imp.source_module,
                    imp.is_relative,
                    all_file_paths,
                    py_roots,
                )
            else:
                target = _resolve_js_ts_import(
                    parsed.file_path,
                    imp.source_module,
                    all_file_paths,
                )

            if target is not None and target != parsed.file_path:
                edge_key = (parsed.file_path, target, imp.line_number)
                if edge_key not in seen_edges:
                    seen_edges.add(edge_key)
                    graph.add_edge(parsed.file_path, target)
                    internal_edges.append(
                        InternalDependencyEdge(
                            source_file=parsed.file_path,
                            target_file=target,
                            import_spec=imp.source_module,
                            line_number=imp.line_number,
                            evidence_source=imp.evidence_source,
                        )
                    )
            elif not imp.is_relative and not imp.source_module.startswith("@/"):
                top_pkg = imp.source_module.split("/")[0].split(".")[0]
                if imp.source_module.startswith("@") and "/" in imp.source_module:
                    parts = imp.source_module.split("/")
                    top_pkg = f"{parts[0]}/{parts[1]}"
                imported_external_keys.add(_normalize_pkg_key(top_pkg))

    # Flag potentially unused direct dependencies (heuristic)
    declared_with_flags: list[DeclaredDependency] = []
    for dep in deduped:
        norm = _normalize_pkg_key(dep.name)
        is_unused = dep.dependency_type == "DIRECT" and norm not in imported_external_keys
        declared_with_flags.append(
            DeclaredDependency(
                ecosystem=dep.ecosystem,
                name=dep.name,
                version_spec=dep.version_spec,
                dependency_type=dep.dependency_type,
                manifest_path=dep.manifest_path,
                is_unused_candidate=is_unused,
                canonical_name=dep.canonical_name,
                resolved_version=dep.resolved_version,
                category=dep.category,
                is_direct=dep.is_direct,
                source_manifests=dep.source_manifests,
                dependency_group=dep.dependency_group,
            )
        )

    cycles: list[list[str]] = []
    for idx, cycle in enumerate(nx.simple_cycles(graph)):
        if idx >= 50:
            break
        cycles.append(list(cycle))

    depth = 0
    if graph.number_of_nodes() > 0 and graph.number_of_edges() > 0:
        condensation = nx.condensation(graph)
        if condensation.number_of_edges() > 0:
            depth = int(nx.dag_longest_path_length(condensation))
        elif cycles:
            depth = 1

    coupling: list[ModuleCoupling] = []
    for node in sorted(graph.nodes()):
        fan_in = int(graph.in_degree(node))
        fan_out = int(graph.out_degree(node))
        total = fan_in + fan_out
        instability = round(fan_out / total, 3) if total > 0 else 0.0
        coupling.append(
            ModuleCoupling(
                file_path=str(node),
                fan_in=fan_in,
                fan_out=fan_out,
                instability=instability,
            )
        )
    coupling.sort(key=lambda item: (-(item.fan_in + item.fan_out), item.file_path))

    return DependencyAnalysisResult(
        declared_dependencies=declared_with_flags,
        internal_edges=internal_edges,
        circular_dependencies=cycles,
        coupling_metrics=coupling,
        max_dependency_depth=depth,
        total_nodes=int(graph.number_of_nodes()),
        parsing_limitations=limitations,
    )
