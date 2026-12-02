"""External manifest dependency extraction and NetworkX internal dependency graph."""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import networkx as nx
from language_adapters.models import FileParseResult

from analysis_core.ingestion.indexer import IndexedFile


@dataclass(frozen=True)
class DeclaredDependency:
    """External package declared in a repository manifest."""

    ecosystem: str
    name: str
    version_spec: str
    dependency_type: str
    manifest_path: str
    is_unused_candidate: bool = False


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


def _extract_package_json_deps(repo_root: Path, rel_path: str) -> list[DeclaredDependency]:
    try:
        data = json.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, dict):
        return []

    deps: list[DeclaredDependency] = []
    for section, dep_type in (("dependencies", "DIRECT"), ("devDependencies", "DEV")):
        block = data.get(section)
        if isinstance(block, dict):
            for name, ver in block.items():
                deps.append(
                    DeclaredDependency(
                        ecosystem="npm",
                        name=str(name),
                        version_spec=str(ver),
                        dependency_type=dep_type,
                        manifest_path=rel_path,
                    )
                )
    return deps


def _split_req_spec(raw_spec: str) -> tuple[str, str]:
    clean = raw_spec.split(";", 1)[0].strip()
    match = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?(.*)$", clean)
    if not match:
        return clean, "*"
    return match.group(1), match.group(2).strip() or "*"


def _extract_pyproject_deps(repo_root: Path, rel_path: str) -> list[DeclaredDependency]:
    try:
        data = tomllib.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return []

    deps: list[DeclaredDependency] = []
    proj_deps = data.get("project", {}).get("dependencies")
    if isinstance(proj_deps, list):
        for raw in proj_deps:
            name, ver = _split_req_spec(str(raw))
            if name:
                deps.append(
                    DeclaredDependency(
                        ecosystem="PyPI",
                        name=name,
                        version_spec=ver,
                        dependency_type="DIRECT",
                        manifest_path=rel_path,
                    )
                )

    opt_deps = data.get("project", {}).get("optional-dependencies")
    if isinstance(opt_deps, dict):
        for group_items in opt_deps.values():
            if isinstance(group_items, list):
                for raw in group_items:
                    name, ver = _split_req_spec(str(raw))
                    if name:
                        deps.append(
                            DeclaredDependency(
                                ecosystem="PyPI",
                                name=name,
                                version_spec=ver,
                                dependency_type="DEV",
                                manifest_path=rel_path,
                            )
                        )
    return deps


def _extract_requirements_deps(repo_root: Path, rel_path: str) -> list[DeclaredDependency]:
    try:
        lines = (repo_root / rel_path).read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []

    dep_type = "DEV" if "dev" in PurePosixPath(rel_path).name.lower() else "DIRECT"
    deps: list[DeclaredDependency] = []
    for line in lines:
        clean = line.split("#", 1)[0].strip()
        if not clean or clean.startswith(("-", "git+", "http://", "https://")):
            continue
        name, ver = _split_req_spec(clean)
        if name:
            deps.append(
                DeclaredDependency(
                    ecosystem="PyPI",
                    name=name,
                    version_spec=ver,
                    dependency_type=dep_type,
                    manifest_path=rel_path,
                )
            )
    return deps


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
            *(
                _collapse_parts(base_dir.parts + PurePosixPath(import_spec).parts)
            )
        ).as_posix()
        candidates_base.append(resolved)
    elif import_spec.startswith("@/"):
        sub = import_spec.removeprefix("@/")
        candidates_base.append(f"src/{sub}")
        candidates_base.append(sub)
        # Monorepo app prefix match e.g. apps/web/src/...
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
    """Extract manifest dependencies and build a NetworkX internal import graph."""
    raw_declared: list[DeclaredDependency] = []
    for f in indexed_files:
        if not f.is_manifest:
            continue
        fname = PurePosixPath(f.path).name.lower()
        if fname == "package.json":
            raw_declared.extend(_extract_package_json_deps(repo_root, f.path))
        elif fname == "pyproject.toml":
            raw_declared.extend(_extract_pyproject_deps(repo_root, f.path))
        elif fname.startswith("requirements") and fname.endswith(".txt"):
            raw_declared.extend(_extract_requirements_deps(repo_root, f.path))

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
    for dep in raw_declared:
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
    )
