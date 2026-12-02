"""Tree-sitter static analysis adapter for JavaScript and TypeScript/TSX."""

from __future__ import annotations

from pathlib import PurePosixPath

import tree_sitter
import tree_sitter_javascript
import tree_sitter_typescript

from language_adapters.models import (
    ExtractedImport,
    ExtractedSymbol,
    FileParseResult,
    SymbolKind,
)

_JS_LANGUAGE = tree_sitter.Language(tree_sitter_javascript.language())
_TS_LANGUAGE = tree_sitter.Language(tree_sitter_typescript.language_typescript())
_TSX_LANGUAGE = tree_sitter.Language(tree_sitter_typescript.language_tsx())

_JS_EXTENSIONS = {".js", ".jsx", ".mjs", ".cjs"}
_TS_EXTENSIONS = {".ts", ".mts", ".cts"}
_TSX_EXTENSIONS = {".tsx"}

_BRANCH_NODE_TYPES = frozenset(
    {
        "if_statement",
        "for_statement",
        "for_in_statement",
        "while_statement",
        "do_statement",
        "catch_clause",
        "ternary_expression",
        "switch_case",
    }
)

_NESTING_NODE_TYPES = frozenset(
    {
        "if_statement",
        "for_statement",
        "for_in_statement",
        "while_statement",
        "do_statement",
        "try_statement",
        "switch_statement",
    }
)


def _node_text(raw_bytes: bytes, node: tree_sitter.Node | None) -> str:
    if node is None:
        return ""
    return raw_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _strip_quotes(text: str) -> str:
    return text.strip().strip("\"'`")


def _count_sloc(source_text: str) -> tuple[int, int]:
    lines = source_text.splitlines()
    loc = len(lines)
    sloc = sum(
        1
        for line in lines
        if line.strip() and not line.lstrip().startswith(("//", "/*", "*"))
    )
    return loc, sloc


def _count_params(raw_bytes: bytes, func_node: tree_sitter.Node) -> int:
    params_node = func_node.child_by_field_name("parameters")
    if params_node is None:
        param_single = func_node.child_by_field_name("parameter")
        return 1 if param_single is not None else 0
    return sum(
        1
        for child in params_node.named_children
        if child.type
        in {
            "identifier",
            "required_parameter",
            "optional_parameter",
            "rest_pattern",
            "object_pattern",
            "array_pattern",
            "assignment_pattern",
        }
    )


def _js_complexity_and_nesting(
    raw_bytes: bytes,
    func_node: tree_sitter.Node,
) -> tuple[int, int]:
    complexity = 1
    max_depth = 0

    def walk(node: tree_sitter.Node, depth: int, is_root: bool = False) -> None:
        nonlocal complexity, max_depth
        if not is_root and node.type in {
            "function_declaration",
            "function_expression",
            "arrow_function",
            "method_definition",
            "class_declaration",
        }:
            return

        next_depth = depth
        if node.type in _BRANCH_NODE_TYPES:
            complexity += 1
        elif node.type == "binary_expression":
            op_node = node.child_by_field_name("operator")
            if _node_text(raw_bytes, op_node) in {"&&", "||", "??"}:
                complexity += 1

        if not is_root and node.type in _NESTING_NODE_TYPES:
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth

        for child in node.children:
            walk(child, next_depth, is_root=False)

    walk(func_node, 0, is_root=True)
    return complexity, max_depth


class JsTsAdapter:
    """Tree-sitter adapter supporting JavaScript, TypeScript, and TSX."""

    language_name = "JavaScript/TypeScript"

    def supports(self, relative_path: str) -> bool:
        suffix = PurePosixPath(relative_path).suffix.lower()
        return suffix in (_JS_EXTENSIONS | _TS_EXTENSIONS | _TSX_EXTENSIONS)

    def _select_language(self, relative_path: str) -> tuple[str, tree_sitter.Language]:
        suffix = PurePosixPath(relative_path).suffix.lower()
        if suffix in _TSX_EXTENSIONS:
            return "TypeScript", _TSX_LANGUAGE
        if suffix in _TS_EXTENSIONS:
            return "TypeScript", _TS_LANGUAGE
        return "JavaScript", _JS_LANGUAGE

    def parse_file(self, relative_path: str, source_text: str) -> FileParseResult:
        lang_label, ts_lang = self._select_language(relative_path)
        loc, sloc = _count_sloc(source_text)
        raw_bytes = source_text.encode("utf-8", errors="replace")
        parser = tree_sitter.Parser(ts_lang)
        tree = parser.parse(raw_bytes)

        symbols: list[ExtractedSymbol] = []
        imports: list[ExtractedImport] = []
        parse_errors: list[str] = []

        def record_function(
            *,
            node: tree_sitter.Node,
            name: str,
            kind: SymbolKind,
            class_prefix: str | None = None,
        ) -> None:
            start_l = node.start_point.row + 1
            end_l = node.end_point.row + 1
            header_text = _node_text(raw_bytes, node).lstrip()
            is_async = header_text.startswith("async ")
            complexity, nesting = _js_complexity_and_nesting(raw_bytes, node)
            qname = f"{class_prefix}.{name}" if class_prefix else name
            resolved_kind = (
                SymbolKind.ASYNC_FUNCTION
                if is_async and kind == SymbolKind.FUNCTION
                else kind
            )
            symbols.append(
                ExtractedSymbol(
                    kind=resolved_kind,
                    name=name,
                    qualified_name=qname,
                    start_line=start_l,
                    end_line=end_l,
                    line_count=max(end_l - start_l + 1, 1),
                    cyclomatic_complexity=complexity,
                    max_nesting=nesting,
                    parameter_count=_count_params(raw_bytes, node),
                    is_async=is_async,
                    evidence_source="TREE_SITTER",
                )
            )

        def walk(node: tree_sitter.Node, class_prefix: str | None = None) -> None:
            if node.type == "ERROR":
                parse_errors.append(
                    f"Syntax error node at line {node.start_point.row + 1}"
                )

            if node.type == "import_statement":
                source_node = node.child_by_field_name("source")
                mod = _strip_quotes(_node_text(raw_bytes, source_node))
                if mod:
                    imports.append(
                        ExtractedImport(
                            source_module=mod,
                            imported_names=[],
                            line_number=node.start_point.row + 1,
                            is_relative=mod.startswith("."),
                            evidence_source="TREE_SITTER",
                        )
                    )
                return

            if node.type == "call_expression":
                fn_node = node.child_by_field_name("function")
                if _node_text(raw_bytes, fn_node) == "require":
                    args_node = node.child_by_field_name("arguments")
                    if args_node and args_node.named_children:
                        first_arg = args_node.named_children[0]
                        if first_arg.type == "string":
                            mod = _strip_quotes(_node_text(raw_bytes, first_arg))
                            if mod:
                                imports.append(
                                    ExtractedImport(
                                        source_module=mod,
                                        imported_names=[],
                                        line_number=node.start_point.row + 1,
                                        is_relative=mod.startswith("."),
                                        evidence_source="TREE_SITTER",
                                    )
                                )

            if node.type in {"function_declaration", "generator_function_declaration"}:
                name_node = node.child_by_field_name("name")
                fname = _node_text(raw_bytes, name_node) or "<anonymous>"
                record_function(
                    node=node,
                    name=fname,
                    kind=SymbolKind.FUNCTION,
                    class_prefix=class_prefix,
                )
                return

            if node.type == "variable_declarator":
                name_node = node.child_by_field_name("name")
                value_node = node.child_by_field_name("value")
                if (
                    name_node is not None
                    and value_node is not None
                    and value_node.type in {"arrow_function", "function_expression"}
                ):
                    record_function(
                        node=value_node,
                        name=_node_text(raw_bytes, name_node),
                        kind=SymbolKind.FUNCTION,
                        class_prefix=class_prefix,
                    )
                    return

            if node.type == "class_declaration":
                name_node = node.child_by_field_name("name")
                cname = _node_text(raw_bytes, name_node) or "<AnonymousClass>"
                start_l = node.start_point.row + 1
                end_l = node.end_point.row + 1
                qname = f"{class_prefix}.{cname}" if class_prefix else cname
                symbols.append(
                    ExtractedSymbol(
                        kind=SymbolKind.CLASS,
                        name=cname,
                        qualified_name=qname,
                        start_line=start_l,
                        end_line=end_l,
                        line_count=max(end_l - start_l + 1, 1),
                        cyclomatic_complexity=1,
                        max_nesting=0,
                        parameter_count=0,
                        is_async=False,
                        evidence_source="TREE_SITTER",
                    )
                )
                body = node.child_by_field_name("body")
                if body is not None:
                    for child in body.children:
                        walk(child, class_prefix=qname)
                return

            if node.type == "method_definition":
                name_node = node.child_by_field_name("name")
                mname = _node_text(raw_bytes, name_node) or "<method>"
                record_function(
                    node=node,
                    name=mname,
                    kind=SymbolKind.METHOD,
                    class_prefix=class_prefix,
                )
                return

            for child in node.children:
                walk(child, class_prefix=class_prefix)

        walk(tree.root_node)
        return FileParseResult(
            file_path=relative_path,
            language=lang_label,
            parser_backend=f"tree-sitter-{lang_label.lower()}",
            loc=loc,
            sloc=sloc,
            symbols=symbols,
            imports=imports,
            parse_errors=parse_errors,
        )
