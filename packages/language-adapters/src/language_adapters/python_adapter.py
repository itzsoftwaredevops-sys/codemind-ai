"""Python AST + Tree-sitter static analysis adapter."""

from __future__ import annotations

import ast
from pathlib import PurePosixPath

import tree_sitter
import tree_sitter_python

from language_adapters.models import (
    ExtractedImport,
    ExtractedSymbol,
    FileParseResult,
    SymbolKind,
)

_PY_LANGUAGE = tree_sitter.Language(tree_sitter_python.language())


def _count_sloc(source_text: str) -> tuple[int, int]:
    lines = source_text.splitlines()
    loc = len(lines)
    sloc = sum(1 for line in lines if line.strip() and not line.lstrip().startswith("#"))
    return loc, sloc


def _decorator_label(node: ast.expr) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return "<decorator>"


def _function_complexity_and_nesting(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[int, int]:
    """Compute cyclomatic complexity and max nesting depth for a single Python function."""
    complexity = 1
    max_depth = 0

    def walk(node: ast.AST, depth: int) -> None:
        nonlocal complexity, max_depth
        next_depth = depth
        if isinstance(
            node,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.ExceptHandler,
                ast.With,
                ast.AsyncWith,
                ast.Match,
            ),
        ):
            if not isinstance(node, (ast.With, ast.AsyncWith, ast.Match)):
                complexity += 1
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
        elif isinstance(node, ast.IfExp):
            complexity += 1
        elif isinstance(node, ast.BoolOp):
            complexity += max(len(node.values) - 1, 0)
        elif isinstance(node, ast.comprehension):
            complexity += len(node.ifs)
        elif isinstance(node, ast.match_case):
            complexity += 1

        for child in ast.iter_child_nodes(node):
            # Do not fold nested function/class bodies into outer function's complexity
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            walk(child, next_depth)

    for stmt in func_node.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        walk(stmt, 0)

    return complexity, max_depth


def _param_count(args: ast.arguments) -> int:
    total = len(args.posonlyargs) + len(args.args) + len(args.kwonlyargs)
    if args.vararg is not None:
        total += 1
    if args.kwarg is not None:
        total += 1
    return total


class PythonAdapter:
    """Static parser for Python using stdlib ast with Tree-sitter fallback on syntax errors."""

    language_name = "Python"

    def supports(self, relative_path: str) -> bool:
        return PurePosixPath(relative_path).suffix.lower() in {".py", ".pyi"}

    def _parse_with_tree_sitter_fallback(
        self,
        relative_path: str,
        source_text: str,
        syntax_err: str,
    ) -> FileParseResult:
        loc, sloc = _count_sloc(source_text)
        parser = tree_sitter.Parser(_PY_LANGUAGE)
        raw_bytes = source_text.encode("utf-8", errors="replace")
        tree = parser.parse(raw_bytes)
        symbols: list[ExtractedSymbol] = []
        imports: list[ExtractedImport] = []

        def visit(node: tree_sitter.Node) -> None:
            if node.type == "import_statement":
                text = raw_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")
                mod = text.removeprefix("import").strip().split()[0].split(",")[0]
                if mod:
                    imports.append(
                        ExtractedImport(
                            source_module=mod,
                            imported_names=[],
                            line_number=node.start_point.row + 1,
                            is_relative=False,
                            evidence_source="TREE_SITTER_FALLBACK",
                        )
                    )
            elif node.type == "function_definition":
                name_node = node.child_by_field_name("name")
                fname = (
                    raw_bytes[name_node.start_byte : name_node.end_byte].decode(
                        "utf-8", errors="replace"
                    )
                    if name_node
                    else "<anonymous>"
                )
                start_l = node.start_point.row + 1
                end_l = node.end_point.row + 1
                symbols.append(
                    ExtractedSymbol(
                        kind=SymbolKind.FUNCTION,
                        name=fname,
                        qualified_name=fname,
                        start_line=start_l,
                        end_line=end_l,
                        line_count=max(end_l - start_l + 1, 1),
                        cyclomatic_complexity=1,
                        max_nesting=0,
                        parameter_count=0,
                        is_async=False,
                        evidence_source="TREE_SITTER_FALLBACK",
                    )
                )
            for child in node.children:
                visit(child)

        visit(tree.root_node)
        return FileParseResult(
            file_path=relative_path,
            language=self.language_name,
            parser_backend="tree-sitter-python-fallback",
            loc=loc,
            sloc=sloc,
            symbols=symbols,
            imports=imports,
            parse_errors=[syntax_err],
            unsupported_constructs=["python_ast_syntax_fallback"],
        )

    def parse_file(self, relative_path: str, source_text: str) -> FileParseResult:
        loc, sloc = _count_sloc(source_text)
        try:
            tree = ast.parse(source_text, filename=relative_path)
        except SyntaxError as exc:
            return self._parse_with_tree_sitter_fallback(
                relative_path,
                source_text,
                f"SyntaxError at line {exc.lineno}: {exc.msg}",
            )

        symbols: list[ExtractedSymbol] = []
        imports: list[ExtractedImport] = []

        def visit_block(nodes: list[ast.stmt], class_prefix: str | None = None) -> None:
            for node in nodes:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(
                            ExtractedImport(
                                source_module=alias.name,
                                imported_names=[alias.asname or alias.name],
                                line_number=node.lineno,
                                is_relative=False,
                                evidence_source="PYTHON_AST",
                            )
                        )
                elif isinstance(node, ast.ImportFrom):
                    dots = "." * (node.level or 0)
                    mod = f"{dots}{node.module or ''}"
                    imports.append(
                        ExtractedImport(
                            source_module=mod or ".",
                            imported_names=[a.name for a in node.names],
                            line_number=node.lineno,
                            is_relative=bool(node.level and node.level > 0),
                            evidence_source="PYTHON_AST",
                        )
                    )
                elif isinstance(node, ast.ClassDef):
                    end_l = node.end_lineno or node.lineno
                    qname = f"{class_prefix}.{node.name}" if class_prefix else node.name
                    symbols.append(
                        ExtractedSymbol(
                            kind=SymbolKind.CLASS,
                            name=node.name,
                            qualified_name=qname,
                            start_line=node.lineno,
                            end_line=end_l,
                            line_count=max(end_l - node.lineno + 1, 1),
                            cyclomatic_complexity=1,
                            max_nesting=0,
                            parameter_count=len(node.bases),
                            is_async=False,
                            decorators=[_decorator_label(d) for d in node.decorator_list],
                            evidence_source="PYTHON_AST",
                        )
                    )
                    visit_block(node.body, class_prefix=qname)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    end_l = node.end_lineno or node.lineno
                    is_async = isinstance(node, ast.AsyncFunctionDef)
                    kind = (
                        SymbolKind.METHOD
                        if class_prefix
                        else (SymbolKind.ASYNC_FUNCTION if is_async else SymbolKind.FUNCTION)
                    )
                    qname = f"{class_prefix}.{node.name}" if class_prefix else node.name
                    complexity, nesting = _function_complexity_and_nesting(node)
                    symbols.append(
                        ExtractedSymbol(
                            kind=kind,
                            name=node.name,
                            qualified_name=qname,
                            start_line=node.lineno,
                            end_line=end_l,
                            line_count=max(end_l - node.lineno + 1, 1),
                            cyclomatic_complexity=complexity,
                            max_nesting=nesting,
                            parameter_count=_param_count(node.args),
                            is_async=is_async,
                            decorators=[_decorator_label(d) for d in node.decorator_list],
                            evidence_source="PYTHON_AST",
                        )
                    )

        visit_block(tree.body)
        return FileParseResult(
            file_path=relative_path,
            language=self.language_name,
            parser_backend="python-ast",
            loc=loc,
            sloc=sloc,
            symbols=symbols,
            imports=imports,
        )
