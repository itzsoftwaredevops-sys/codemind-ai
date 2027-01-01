"""Static API endpoint discovery and OpenAPI/Markdown documentation generation."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from analysis_core.ingestion.indexer import IndexedFile

_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


@dataclass(frozen=True)
class ApiEndpointRecord:
    """Extracted HTTP endpoint with confidence and source location."""

    http_method: str
    route_path: str
    handler_name: str
    file_path: str
    line_number: int
    request_schema: dict[str, Any] = field(default_factory=dict)
    response_schema: dict[str, Any] = field(default_factory=dict)
    auth_detected: bool = False
    confidence: float = 0.9
    extraction_source: str = "PYTHON_AST"


def _normalize_route_path(*segments: str) -> str:
    joined = "/".join(seg.strip("/") for seg in segments if seg and seg.strip("/"))
    return f"/{joined}" if joined else "/"


def _detect_python_auth(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for dec in func_node.decorator_list:
        dec_text = ast.unparse(dec).lower()
        if any(tok in dec_text for tok in ("login_required", "auth", "permission", "jwt")):
            return True
    for arg in list(func_node.args.posonlyargs) + list(func_node.args.args) + list(
        func_node.args.kwonlyargs
    ):
        ann = ast.unparse(arg.annotation).lower() if arg.annotation else ""
        if any(
            tok in ann or tok in arg.arg.lower()
            for tok in ("currentuser", "current_user", "require_", "auth", "security")
        ):
            return True
    for default in func_node.args.defaults + [d for d in func_node.args.kw_defaults if d]:
        text = ast.unparse(default).lower()
        if "depends(" in text and any(
            tok in text for tok in ("current_user", "auth", "token", "role", "security")
        ):
            return True
    return False


def _extract_python_schemas(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[dict[str, Any], dict[str, Any]]:
    req: dict[str, Any] = {}
    for arg in list(func_node.args.args) + list(func_node.args.kwonlyargs):
        if arg.arg in {"self", "cls", "request", "response", "db"}:
            continue
        if arg.annotation is not None:
            ann_str = ast.unparse(arg.annotation)
            if ann_str not in {"DbSession", "CurrentUser", "ActiveSettings", "Request", "Response"}:
                req[arg.arg] = ann_str

    resp: dict[str, Any] = {}
    if func_node.returns is not None:
        resp["return_type"] = ast.unparse(func_node.returns)
    return req, resp


def _extract_python_endpoints(file_path: str, source_text: str) -> list[ApiEndpointRecord]:
    try:
        tree = ast.parse(source_text, filename=file_path)
    except SyntaxError:
        return []

    router_prefixes: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and isinstance(node.value, ast.Call):
                call_name = (
                    node.value.func.id
                    if isinstance(node.value.func, ast.Name)
                    else (
                        node.value.func.attr
                        if isinstance(node.value.func, ast.Attribute)
                        else ""
                    )
                )
                if call_name in {"APIRouter", "Blueprint"}:
                    prefix = ""
                    for kw in node.value.keywords:
                        if (
                            kw.arg in {"prefix", "url_prefix"}
                            and isinstance(kw.value, ast.Constant)
                            and isinstance(kw.value.value, str)
                        ):
                            prefix = kw.value.value
                    router_prefixes[target.id] = prefix

    endpoints: list[ApiEndpointRecord] = []
    for ast_node in ast.walk(tree):
        if isinstance(ast_node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            req_schema, resp_schema = _extract_python_schemas(ast_node)
            auth = _detect_python_auth(ast_node)
            for dec in ast_node.decorator_list:
                if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
                    continue
                method_attr = dec.func.attr.lower()
                obj_name = dec.func.value.id if isinstance(dec.func.value, ast.Name) else ""
                prefix = router_prefixes.get(obj_name, "")

                raw_path: str | None = None
                if dec.args and isinstance(dec.args[0], ast.Constant) and isinstance(
                    dec.args[0].value, str
                ):
                    raw_path = dec.args[0].value
                else:
                    for kw in dec.keywords:
                        if (
                            kw.arg == "path"
                            and isinstance(kw.value, ast.Constant)
                            and isinstance(kw.value.value, str)
                        ):
                            raw_path = kw.value.value

                if raw_path is None:
                    continue

                if method_attr in _HTTP_METHODS:
                    endpoints.append(
                        ApiEndpointRecord(
                            http_method=method_attr.upper(),
                            route_path=_normalize_route_path(prefix, raw_path),
                            handler_name=ast_node.name,
                            file_path=file_path,
                            line_number=ast_node.lineno,
                            request_schema=req_schema,
                            response_schema=resp_schema,
                            auth_detected=auth,
                            confidence=0.95,
                            extraction_source="PYTHON_AST",
                        )
                    )
                elif method_attr in {"route", "api_route"}:
                    methods = ["GET"]
                    for kw in dec.keywords:
                        if kw.arg == "methods" and isinstance(kw.value, ast.List | ast.Tuple):
                            parsed_methods = [
                                str(el.value).upper()
                                for el in kw.value.elts
                                if isinstance(el, ast.Constant) and isinstance(el.value, str)
                            ]
                            if parsed_methods:
                                methods = parsed_methods
                    for http_m in methods:
                        endpoints.append(
                            ApiEndpointRecord(
                                http_method=http_m,
                                route_path=_normalize_route_path(prefix, raw_path),
                                handler_name=ast_node.name,
                                file_path=file_path,
                                line_number=ast_node.lineno,
                                request_schema=req_schema,
                                response_schema=resp_schema,
                                auth_detected=auth,
                                confidence=0.9,
                                extraction_source="PYTHON_AST",
                            )
                        )
        elif isinstance(ast_node, ast.Call) and file_path.endswith("urls.py"):
            func_name = (
                ast_node.func.id
                if isinstance(ast_node.func, ast.Name)
                else (ast_node.func.attr if isinstance(ast_node.func, ast.Attribute) else "")
            )
            if func_name in {"path", "re_path"} and len(ast_node.args) >= 2:
                route_arg, view_arg = ast_node.args[0], ast_node.args[1]
                if isinstance(route_arg, ast.Constant) and isinstance(route_arg.value, str):
                    endpoints.append(
                        ApiEndpointRecord(
                            http_method="ANY",
                            route_path=_normalize_route_path(route_arg.value),
                            handler_name=ast.unparse(view_arg),
                            file_path=file_path,
                            line_number=ast_node.lineno,
                            auth_detected=False,
                            confidence=0.8,
                            extraction_source="PYTHON_AST",
                        )
                    )

    return endpoints


_EXPRESS_ROUTE_RE = re.compile(
    r"""\b([A-Za-z_$][A-Za-z0-9_$]*)\.(get|post|put|patch|delete|options|head)\s*\(\s*["'`]([^"'`]+)["'`]([^)]*)\)""",
    re.IGNORECASE,
)
_EXPRESS_USE_PREFIX_RE = re.compile(
    r"""\b([A-Za-z_$][A-Za-z0-9_$]*)\.use\s*\(\s*["'`]([^"'`]+)["'`]\s*,\s*([^)]+)\)"""
)
_EXPRESS_USE_PLAIN_RE = re.compile(
    r"""\b([A-Za-z_$][A-Za-z0-9_$]*)\.use\s*\(\s*([^"'`\s][^)]*)\)"""
)
_EXPRESS_IMPORT_DEFAULT_RE = re.compile(
    r"""import\s+(?:\*\s+as\s+)?([A-Za-z_$][A-Za-z0-9_$]*)\s*(?:,\s*\{[^}]*\})?\s*from\s*["']express["']"""
)
_EXPRESS_IMPORT_NAMED_RE = re.compile(
    r"""import\s+(?:[A-Za-z_$][A-Za-z0-9_$]*\s*,\s*)?\{([^}]*)\}\s*from\s*["']express["']"""
)
_EXPRESS_CJS_DEFAULT_RE = re.compile(
    r"""(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*require\s*\(\s*["']express["']\s*\)"""
)
_EXPRESS_CJS_NAMED_RE = re.compile(
    r"""(?:const|let|var)\s*\{([^}]*)\}\s*=\s*require\s*\(\s*["']express["']\s*\)"""
)
_JS_VAR_DECL_RE = re.compile(
    r"""(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*(?::[^=;\n]+)?=\s*([^;\n]+)"""
)
_JS_EXPORT_DEFAULT_RE = re.compile(
    r"""export\s+default\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*;?"""
)
_JS_EXPORT_BRACE_RE = re.compile(r"""export\s*\{([^}]*)\}""")
_JS_MODULE_EXPORTS_DEFAULT_RE = re.compile(
    r"""module\.exports\s*=\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*;?"""
)
_JS_MODULE_EXPORTS_PROP_RE = re.compile(
    r"""(?:module\.)?exports\.([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*;?"""
)
_JS_REL_IMPORT_DEFAULT_RE = re.compile(
    r"""import\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*(?:,\s*\{[^}]*\})?\s*from\s*["'](\.[^"']+)["']"""
)
_JS_REL_IMPORT_NAMED_RE = re.compile(
    r"""import\s+(?:[A-Za-z_$][A-Za-z0-9_$]*\s*,\s*)?\{([^}]*)\}\s*from\s*["'](\.[^"']+)["']"""
)
_JS_REL_CJS_DEFAULT_RE = re.compile(
    r"""(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*require\s*\(\s*["'](\.[^"']+)["']\s*\)"""
)
_JS_REL_CJS_NAMED_RE = re.compile(
    r"""(?:const|let|var)\s*\{([^}]*)\}\s*=\s*require\s*\(\s*["'](\.[^"']+)["']\s*\)"""
)
_AUTH_HINT_TOKENS = ("auth", "protect", "guard", "jwt", "verify", "session")
_NEST_CONTROLLER_RE = re.compile(
    r"""@Controller\s*\(\s*(?:["'`]([^"'`]*)["'`])?\s*\)"""
)
_NEST_METHOD_RE = re.compile(
    r"""@(Get|Post|Put|Patch|Delete|Options|Head)\s*\(\s*(?:["'`]([^"'`]*)["'`])?\s*\)"""
)
_NEXT_ROUTE_HANDLER_RE = re.compile(
    r"""export\s+(?:async\s+)?function\s+(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\b"""
)


def _strip_js_comments_preserving_lines(source_text: str) -> str:
    """Blank line/block comment text while preserving line count and string literals."""
    out: list[str] = []
    i = 0
    n = len(source_text)
    in_str: str | None = None
    while i < n:
        ch = source_text[i]
        nxt = source_text[i + 1] if i + 1 < n else ""
        if in_str is not None:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(nxt)
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue
        if ch in {"'", '"', "`"}:
            in_str = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and nxt == "/":
            while i < n and source_text[i] != "\n":
                out.append(" ")
                i += 1
            continue
        if ch == "/" and nxt == "*":
            out.append("  ")
            i += 2
            while i < n and not (source_text[i] == "*" and i + 1 < n and source_text[i + 1] == "/"):
                out.append("\n" if source_text[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append("  ")
                i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _resolve_relative_js_module(
    source_file: str,
    specifier: str,
    known_files: set[str],
) -> str | None:
    """Resolve a relative ESM/CJS import specifier to a known repository POSIX file path."""
    src_posix = source_file.replace("\\", "/")
    base_parts = src_posix.split("/")[:-1]
    for part in specifier.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if base_parts:
                base_parts.pop()
        else:
            base_parts.append(part)
    candidate = "/".join(base_parts)
    if candidate in known_files:
        return candidate
    for suffix in (
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".mts",
        ".mjs",
        "/index.ts",
        "/index.tsx",
        "/index.js",
        "/index.jsx",
    ):
        if f"{candidate}{suffix}" in known_files:
            return f"{candidate}{suffix}"
    return None


def _parse_express_file_facts(
    file_path: str,
    source_text: str,
    known_files: set[str],
) -> dict[str, Any]:
    """Extract Express aliases, proven app/router vars, imports, exports, mounts, and routes."""
    cleaned = _strip_js_comments_preserving_lines(source_text)
    lines = cleaned.splitlines()

    express_aliases: set[str] = set()
    router_ctor_aliases: set[str] = set()
    for m in _EXPRESS_IMPORT_DEFAULT_RE.finditer(cleaned):
        express_aliases.add(m.group(1))
    for m in _EXPRESS_CJS_DEFAULT_RE.finditer(cleaned):
        express_aliases.add(m.group(1))
    for regex in (_EXPRESS_IMPORT_NAMED_RE, _EXPRESS_CJS_NAMED_RE):
        for m in regex.finditer(cleaned):
            sep = " as " if regex is _EXPRESS_IMPORT_NAMED_RE else ":"
            for item in m.group(1).split(","):
                part = item.strip()
                if not part:
                    continue
                if sep in part:
                    orig, alias = [s.strip() for s in part.split(sep, 1)]
                    if orig == "Router" and alias:
                        router_ctor_aliases.add(alias)
                elif part == "Router":
                    router_ctor_aliases.add("Router")

    # Track relative imports: local_name -> (target_file, exported_name_or_default)
    imported_refs: dict[str, tuple[str, str]] = {}
    for m in _JS_REL_IMPORT_DEFAULT_RE.finditer(cleaned):
        target = _resolve_relative_js_module(file_path, m.group(2), known_files)
        if target:
            imported_refs[m.group(1)] = (target, "default")
    for m in _JS_REL_CJS_DEFAULT_RE.finditer(cleaned):
        target = _resolve_relative_js_module(file_path, m.group(2), known_files)
        if target:
            imported_refs[m.group(1)] = (target, "default")
    for regex in (_JS_REL_IMPORT_NAMED_RE, _JS_REL_CJS_NAMED_RE):
        sep = " as " if regex is _JS_REL_IMPORT_NAMED_RE else ":"
        for m in regex.finditer(cleaned):
            target = _resolve_relative_js_module(file_path, m.group(2), known_files)
            if not target:
                continue
            for item in m.group(1).split(","):
                part = item.strip()
                if not part:
                    continue
                if sep in part:
                    orig, local = [s.strip() for s in part.split(sep, 1)]
                    if orig and local:
                        imported_refs[local] = (target, orig)
                else:
                    imported_refs[part] = (target, part)

    # Identify proven Express app/router variables vs unrelated variables
    proven_vars: set[str] = set()
    non_express_vars: set[str] = set()
    exports: dict[str, str] = {}

    for m in _JS_VAR_DECL_RE.finditer(cleaned):
        var_name = m.group(1)
        rhs = m.group(2).strip()
        is_express_app = any(
            re.match(rf"^{re.escape(alias)}\s*\(", rhs) for alias in express_aliases
        )
        is_express_router = (
            any(
                re.match(rf"^{re.escape(alias)}\.Router\s*\(", rhs) for alias in express_aliases
            )
            or any(
                re.match(rf"^{re.escape(ctor)}\s*\(", rhs) for ctor in router_ctor_aliases
            )
            or bool(re.match(r"""^require\s*\(\s*["']express["']\s*\)\.Router\s*\(""", rhs))
        )
        if is_express_app or is_express_router:
            proven_vars.add(var_name)
        elif not re.match(r"""^require\s*\(""", rhs):
            non_express_vars.add(var_name)
        if m.group(0).lstrip().startswith("export "):
            exports[var_name] = var_name

    # Also treat bare identifiers imported from express-free snippet files as non-express
    for local_name in imported_refs:
        if local_name not in proven_vars:
            non_express_vars.add(local_name)

    for m in _JS_EXPORT_DEFAULT_RE.finditer(cleaned):
        exports["default"] = m.group(1)
    for m in _JS_MODULE_EXPORTS_DEFAULT_RE.finditer(cleaned):
        exports["default"] = m.group(1)
    for m in _JS_MODULE_EXPORTS_PROP_RE.finditer(cleaned):
        exports[m.group(1)] = m.group(2)
    for m in _JS_EXPORT_BRACE_RE.finditer(cleaned):
        for item in m.group(1).split(","):
            part = item.strip()
            if not part:
                continue
            if " as " in part:
                local, exp_name = [s.strip() for s in part.split(" as ", 1)]
                if local and exp_name:
                    exports[exp_name] = local
            else:
                exports[part] = part

    # Legacy bare `app`/`router` fallback only when not shadowed by a non-Express binding
    active_vars = set(proven_vars)
    for fallback in ("app", "router"):
        if fallback not in non_express_vars:
            active_vars.add(fallback)

    # Mount calls: (parent_var, prefix, child_var, auth_hint)
    mounts: list[tuple[str, str, str, bool]] = []
    for line in lines:
        matched_prefixed = False
        for m in _EXPRESS_USE_PREFIX_RE.finditer(line):
            matched_prefixed = True
            parent_var, mount_prefix, args_tail = m.group(1), m.group(2), m.group(3)
            if parent_var not in active_vars:
                continue
            auth_hint = any(tok in args_tail.lower() for tok in _AUTH_HINT_TOKENS)
            arg_ids = [
                tok.strip()
                for tok in args_tail.split(",")
                if re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", tok.strip())
            ]
            if arg_ids:
                child_var = arg_ids[-1]
                mounts.append((parent_var, mount_prefix, child_var, auth_hint))
        if matched_prefixed:
            continue
        for m in _EXPRESS_USE_PLAIN_RE.finditer(line):
            parent_var, args_tail = m.group(1), m.group(2)
            if parent_var not in active_vars:
                continue
            auth_hint = any(tok in args_tail.lower() for tok in _AUTH_HINT_TOKENS)
            arg_ids = [
                tok.strip()
                for tok in args_tail.split(",")
                if re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", tok.strip())
            ]
            if arg_ids:
                child_var = arg_ids[-1]
                if child_var in proven_vars or child_var in imported_refs:
                    mounts.append((parent_var, "", child_var, auth_hint))

    # Raw route declarations
    raw_routes: list[tuple[str, str, str, str, int, bool]] = []
    for idx, line in enumerate(lines, start=1):
        for m in _EXPRESS_ROUTE_RE.finditer(line):
            obj_var = m.group(1)
            if obj_var not in active_vars:
                continue
            method = m.group(2).upper()
            path_str = m.group(3)
            tail = m.group(4)
            auth = any(tok in tail.lower() for tok in _AUTH_HINT_TOKENS)
            handler_name = "<inline>"
            if "(" not in tail and "=>" not in tail and "function" not in tail:
                handler_match = re.search(r",\s*([A-Za-z_][A-Za-z0-9_.]*)\s*$", tail)
                if handler_match:
                    handler_name = handler_match.group(1)
            raw_routes.append((obj_var, method, path_str, handler_name, idx, auth))

    return {
        "proven_vars": proven_vars,
        "imported_refs": imported_refs,
        "exports": exports,
        "mounts": mounts,
        "raw_routes": raw_routes,
    }


def _extract_js_ts_special_endpoints(file_path: str, source_text: str) -> list[ApiEndpointRecord]:
    """Extract Next.js App Router or NestJS endpoints for a single file."""
    endpoints: list[ApiEndpointRecord] = []
    lines = source_text.splitlines()

    # 1. Next.js App Router API routes: .../app/api/.../route.ts
    normalized_posix = file_path.replace("\\", "/")
    next_match = re.search(
        r"(?:^|/)app(/api(?:/[^/]+)*)/route\.(?:ts|tsx|js|jsx)$",
        normalized_posix,
    )
    if next_match:
        route_path = next_match.group(1) or "/api"
        auth_hint = any(
            tok in source_text.lower()
            for tok in ("getsession", "getcurrentuser", "authorization", "jwt", "verifytoken")
        )
        for idx, line in enumerate(lines, start=1):
            m = _NEXT_ROUTE_HANDLER_RE.search(line)
            if m:
                endpoints.append(
                    ApiEndpointRecord(
                        http_method=m.group(1).upper(),
                        route_path=route_path,
                        handler_name=m.group(1).upper(),
                        file_path=file_path,
                        line_number=idx,
                        auth_detected=auth_hint,
                        confidence=0.95,
                        extraction_source="JS_TS_PATTERN",
                    )
                )
        return endpoints

    # 2. NestJS controllers
    ctrl_match = _NEST_CONTROLLER_RE.search(source_text)
    if ctrl_match:
        prefix = ctrl_match.group(1) or ""
        has_guard = "@UseGuards" in source_text
        for idx, line in enumerate(lines, start=1):
            m = _NEST_METHOD_RE.search(line)
            if m:
                method = m.group(1).upper()
                sub_path = m.group(2) or ""
                handler = "handler"
                for lookahead in lines[idx : min(idx + 5, len(lines))]:
                    fn_m = re.search(r"(?:async\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(", lookahead)
                    if fn_m and not lookahead.strip().startswith("@"):
                        handler = fn_m.group(1)
                        break
                endpoints.append(
                    ApiEndpointRecord(
                        http_method=method,
                        route_path=_normalize_route_path(prefix, sub_path),
                        handler_name=handler,
                        file_path=file_path,
                        line_number=idx,
                        auth_detected=has_guard,
                        confidence=0.9,
                        extraction_source="JS_TS_PATTERN",
                    )
                )
        return endpoints

    return endpoints


def _extract_express_repo_endpoints(
    js_ts_sources: dict[str, str],
) -> list[ApiEndpointRecord]:
    """Two-pass repo-aware Express extractor resolving router aliases and nested mounts."""
    known_files = {p.replace("\\", "/") for p in js_ts_sources}
    posix_to_orig = {p.replace("\\", "/"): p for p in js_ts_sources}
    facts_by_file = {
        p.replace("\\", "/"): _parse_express_file_facts(p, src, known_files)
        for p, src in js_ts_sources.items()
    }

    # Build mount parent map: (child_file, child_var) -> list[(parent_file, parent_var, pfx, auth)]
    parent_mounts: dict[tuple[str, str], list[tuple[str, str, str, bool]]] = {}
    for fpath, facts in facts_by_file.items():
        imported_refs: dict[str, tuple[str, str]] = facts["imported_refs"]
        for parent_var, mount_prefix, child_var, auth_hint in facts["mounts"]:
            target_key: tuple[str, str] | None = None
            if child_var in imported_refs:
                tgt_file, exp_name = imported_refs[child_var]
                tgt_facts = facts_by_file.get(tgt_file)
                if tgt_facts:
                    local_name = tgt_facts["exports"].get(exp_name)
                    if local_name and local_name in tgt_facts["proven_vars"]:
                        target_key = (tgt_file, local_name)
            elif child_var in facts["proven_vars"]:
                target_key = (fpath, child_var)
            if target_key is not None:
                parent_mounts.setdefault(target_key, []).append(
                    (fpath, parent_var, mount_prefix, auth_hint)
                )

    def _resolve_mounts(
        node: tuple[str, str],
        visited: frozenset[tuple[str, str]],
    ) -> list[tuple[str, bool]]:
        parents = [pm for pm in parent_mounts.get(node, []) if (pm[0], pm[1]) not in visited]
        if not parents:
            return [("", False)]
        resolved: list[tuple[str, bool]] = []
        for p_file, p_var, seg_prefix, seg_auth in parents:
            for anc_prefix, anc_auth in _resolve_mounts(
                (p_file, p_var),
                visited | {node},
            ):
                full_prefix = _normalize_route_path(anc_prefix, seg_prefix)
                resolved.append((full_prefix, anc_auth or seg_auth))
        # Deduplicate preserving order
        seen_res: set[tuple[str, bool]] = set()
        unique: list[tuple[str, bool]] = []
        for item in resolved:
            if item not in seen_res:
                seen_res.add(item)
                unique.append(item)
        return unique

    endpoints: list[ApiEndpointRecord] = []
    for fpath, facts in facts_by_file.items():
        orig_path = posix_to_orig[fpath]
        for obj_var, method, path_str, handler_name, line_no, route_auth in facts["raw_routes"]:
            for mount_prefix, mount_auth in _resolve_mounts(
                (fpath, obj_var),
                frozenset(),
            ):
                endpoints.append(
                    ApiEndpointRecord(
                        http_method=method,
                        route_path=_normalize_route_path(mount_prefix, path_str),
                        handler_name=handler_name,
                        file_path=orig_path,
                        line_number=line_no,
                        auth_detected=route_auth or mount_auth,
                        confidence=0.85,
                        extraction_source="JS_TS_PATTERN",
                    )
                )
    return endpoints


def extract_api_endpoints(
    *,
    repo_root: Path,
    indexed_files: list[IndexedFile],
) -> list[ApiEndpointRecord]:
    """Extract supported HTTP API endpoints across Python, TypeScript, and JavaScript files."""
    endpoints: list[ApiEndpointRecord] = []
    express_candidates: dict[str, str] = {}
    for item in indexed_files:
        if item.is_ignored or item.is_binary or item.size_bytes > 512_000:
            continue
        if item.language not in {"Python", "TypeScript", "JavaScript"}:
            continue
        try:
            content = (repo_root / item.path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        if item.language == "Python":
            endpoints.extend(_extract_python_endpoints(item.path, content))
        else:
            special = _extract_js_ts_special_endpoints(item.path, content)
            if special:
                endpoints.extend(special)
            else:
                express_candidates[item.path] = content

    if express_candidates:
        endpoints.extend(_extract_express_repo_endpoints(express_candidates))

    endpoints.sort(key=lambda ep: (ep.route_path, ep.http_method, ep.file_path, ep.line_number))
    return endpoints


def build_openapi_spec(title: str, endpoints: list[ApiEndpointRecord]) -> dict[str, Any]:
    """Generate an OpenAPI 3.1.0 specification from extracted API endpoints."""
    paths: dict[str, dict[str, Any]] = {}
    for ep in endpoints:
        method_key = ep.http_method.lower()
        if method_key == "any":
            method_key = "get"
        path_item = paths.setdefault(ep.route_path, {})
        operation: dict[str, Any] = {
            "operationId": f"{ep.handler_name}_{ep.line_number}",
            "summary": f"{ep.http_method} {ep.route_path}",
            "description": (
                f"Extracted from `{ep.file_path}:{ep.line_number}` "
                f"(confidence={ep.confidence:.2f}, source={ep.extraction_source})."
            ),
            "responses": {"200": {"description": "Successful response"}},
        }
        if ep.auth_detected:
            operation["security"] = [{"bearerAuth": []}]
        if ep.request_schema:
            operation["x-request-parameters"] = ep.request_schema
        if ep.response_schema:
            operation["x-response-schema"] = ep.response_schema
        path_item[method_key] = operation

    return {
        "openapi": "3.1.0",
        "info": {
            "title": title,
            "version": "0.1.0",
            "description": "Statically extracted API specification generated by CODEMIND AI.",
        },
        "paths": paths,
        "components": {
            "securitySchemes": {
                "bearerAuth": {"type": "http", "scheme": "bearer"},
            }
        },
    }


def build_markdown_api_docs(title: str, endpoints: list[ApiEndpointRecord]) -> str:
    """Generate structured Markdown API documentation from extracted endpoints."""
    lines = [
        f"# {title} — Extracted API Documentation",
        "",
        f"Total endpoints discovered: **{len(endpoints)}**",
        "",
        "| Method | Route | Handler | Auth | Confidence | Source Location |",
        "| :--- | :--- | :--- | :---: | :---: | :--- |",
    ]
    for ep in endpoints:
        auth_label = "Detected" if ep.auth_detected else "None detected"
        lines.append(
            f"| `{ep.http_method}` | `{ep.route_path}` | `{ep.handler_name}` | "
            f"{auth_label} | {ep.confidence:.2f} | `{ep.file_path}:{ep.line_number}` |"
        )
    return "\n".join(lines) + "\n"
