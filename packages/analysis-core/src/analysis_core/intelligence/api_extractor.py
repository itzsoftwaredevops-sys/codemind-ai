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
    r"""\b(?:app|router)\.(get|post|put|patch|delete|options|head)\s*\(\s*["'`]([^"'`]+)["'`]([^)]*)\)""",
    re.IGNORECASE,
)
_NEST_CONTROLLER_RE = re.compile(
    r"""@Controller\s*\(\s*(?:["'`]([^"'`]*)["'`])?\s*\)"""
)
_NEST_METHOD_RE = re.compile(
    r"""@(Get|Post|Put|Patch|Delete|Options|Head)\s*\(\s*(?:["'`]([^"'`]*)["'`])?\s*\)"""
)
_NEXT_ROUTE_HANDLER_RE = re.compile(
    r"""export\s+(?:async\s+)?function\s+(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\b"""
)


def _extract_js_ts_endpoints(file_path: str, source_text: str) -> list[ApiEndpointRecord]:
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

    # 3. Express app/router routes
    for idx, line in enumerate(lines, start=1):
        for m in _EXPRESS_ROUTE_RE.finditer(line):
            method = m.group(1).upper()
            path_str = m.group(2)
            tail = m.group(3)
            auth = any(
                tok in tail.lower()
                for tok in ("auth", "protect", "guard", "jwt", "verify", "session")
            )
            handler_name = "<inline>"
            if "(" not in tail and "=>" not in tail and "function" not in tail:
                handler_match = re.search(r",\s*([A-Za-z_][A-Za-z0-9_.]*)\s*$", tail)
                if handler_match:
                    handler_name = handler_match.group(1)
            endpoints.append(
                ApiEndpointRecord(
                    http_method=method,
                    route_path=_normalize_route_path(path_str),
                    handler_name=handler_name,
                    file_path=file_path,
                    line_number=idx,
                    auth_detected=auth,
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
            endpoints.extend(_extract_js_ts_endpoints(item.path, content))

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
