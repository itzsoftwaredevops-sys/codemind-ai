"""Deterministic framework detection from manifests, configs, and static imports."""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from analysis_core.ingestion.indexer import IndexedFile


@dataclass
class FrameworkDetection:
    """Detected framework paired with verifiable repository evidence."""

    name: str
    ecosystem: str
    evidence: list[str] = field(default_factory=list)


_JS_PACKAGE_FRAMEWORKS: dict[str, str] = {
    "next": "Next.js",
    "react": "React",
    "express": "Express",
    "@nestjs/core": "NestJS",
    "vue": "Vue",
    "@angular/core": "Angular",
}

_PY_PACKAGE_FRAMEWORKS: dict[str, str] = {
    "django": "Django",
    "flask": "Flask",
    "fastapi": "FastAPI",
}

_IMPORT_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("FastAPI", "Python", re.compile(r"^\s*(?:from|import)\s+fastapi\b", re.MULTILINE)),
    ("Django", "Python", re.compile(r"^\s*(?:from|import)\s+django\b", re.MULTILINE)),
    ("Flask", "Python", re.compile(r"^\s*(?:from|import)\s+flask\b", re.MULTILINE)),
    ("React", "JavaScript/TypeScript", re.compile(r"""from\s+["']react["']""")),
    ("Next.js", "JavaScript/TypeScript", re.compile(r"""from\s+["']next(?:/[^"']*)?["']""")),
    ("Express", "JavaScript/TypeScript", re.compile(r"""(?:from|require\()\s*["']express["']""")),
    ("NestJS", "JavaScript/TypeScript", re.compile(r"""from\s+["']@nestjs/""")),
    ("Vue", "JavaScript/TypeScript", re.compile(r"""from\s+["']vue["']""")),
    ("Angular", "JavaScript/TypeScript", re.compile(r"""from\s+["']@angular/""")),
]


def _add_evidence(
    found: dict[str, FrameworkDetection],
    *,
    name: str,
    ecosystem: str,
    evidence: str,
) -> None:
    item = found.get(name)
    if item is None:
        item = FrameworkDetection(name=name, ecosystem=ecosystem)
        found[name] = item
    if evidence not in item.evidence:
        item.evidence.append(evidence)


def _inspect_package_json(
    repo_root: Path,
    rel_path: str,
    found: dict[str, FrameworkDetection],
) -> None:
    try:
        data = json.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    if not isinstance(data, dict):
        return

    deps: dict[str, object] = {}
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        block = data.get(section)
        if isinstance(block, dict):
            deps.update(block)

    for pkg_name, fw_name in _JS_PACKAGE_FRAMEWORKS.items():
        if pkg_name in deps:
            _add_evidence(
                found,
                name=fw_name,
                ecosystem="JavaScript/TypeScript",
                evidence=f"manifest:{rel_path}:{pkg_name}",
            )


def _inspect_pyproject_toml(
    repo_root: Path,
    rel_path: str,
    found: dict[str, FrameworkDetection],
) -> None:
    try:
        data = tomllib.loads((repo_root / rel_path).read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return

    raw_deps: list[str] = []
    project_block = data.get("project")
    if isinstance(project_block, dict):
        proj_deps = project_block.get("dependencies")
        if isinstance(proj_deps, list):
            raw_deps.extend(str(item) for item in proj_deps)

    poetry_deps = data.get("tool", {}).get("poetry", {}).get("dependencies", {})
    if isinstance(poetry_deps, dict):
        raw_deps.extend(str(key) for key in poetry_deps)

    joined = "\n".join(raw_deps).lower()
    for pkg_name, fw_name in _PY_PACKAGE_FRAMEWORKS.items():
        if re.search(rf"\b{re.escape(pkg_name)}\b", joined):
            _add_evidence(
                found,
                name=fw_name,
                ecosystem="Python",
                evidence=f"manifest:{rel_path}:{pkg_name}",
            )


def _inspect_requirements_txt(
    repo_root: Path,
    rel_path: str,
    found: dict[str, FrameworkDetection],
) -> None:
    try:
        text = (repo_root / rel_path).read_text(encoding="utf-8", errors="ignore").lower()
    except OSError:
        return
    for line in text.splitlines():
        clean = line.split("#", 1)[0].strip()
        if not clean:
            continue
        pkg = re.split(r"[=<>!~;\[\s]", clean, maxsplit=1)[0]
        if pkg in _PY_PACKAGE_FRAMEWORKS:
            _add_evidence(
                found,
                name=_PY_PACKAGE_FRAMEWORKS[pkg],
                ecosystem="Python",
                evidence=f"manifest:{rel_path}:{pkg}",
            )


def detect_frameworks(
    repo_root: Path,
    indexed_files: list[IndexedFile],
) -> list[FrameworkDetection]:
    """Detect supported JS/TS and Python frameworks using manifests, configs, and imports."""
    found: dict[str, FrameworkDetection] = {}

    for f in indexed_files:
        if f.is_ignored:
            continue
        filename = PurePosixPath(f.path).name.lower()

        if filename == "package.json":
            _inspect_package_json(repo_root, f.path, found)
        elif filename == "pyproject.toml":
            _inspect_pyproject_toml(repo_root, f.path, found)
        elif filename.startswith("requirements") and filename.endswith(".txt"):
            _inspect_requirements_txt(repo_root, f.path, found)
        elif filename.startswith("next.config."):
            _add_evidence(
                found,
                name="Next.js",
                ecosystem="JavaScript/TypeScript",
                evidence=f"config:{f.path}",
            )
        elif filename == "angular.json":
            _add_evidence(
                found,
                name="Angular",
                ecosystem="JavaScript/TypeScript",
                evidence=f"config:{f.path}",
            )
        elif filename == "nest-cli.json":
            _add_evidence(
                found,
                name="NestJS",
                ecosystem="JavaScript/TypeScript",
                evidence=f"config:{f.path}",
            )

        if f.language in {"Python", "TypeScript", "JavaScript"} and not f.is_binary:
            if f.size_bytes > 512_000:
                continue
            try:
                content = (repo_root / f.path).read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for fw_name, ecosystem, pattern in _IMPORT_PATTERNS:
                if pattern.search(content):
                    _add_evidence(
                        found,
                        name=fw_name,
                        ecosystem=ecosystem,
                        evidence=f"import:{f.path}",
                    )

    return sorted(found.values(), key=lambda item: item.name)
