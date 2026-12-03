"""Static database schema and ER relationship extraction (Prisma, SQLAlchemy, SQL DDL)."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from analysis_core.ingestion.indexer import IndexedFile


@dataclass(frozen=True)
class DatabaseField:
    """Column or field discovered in an ORM model, Prisma model, or SQL DDL."""

    name: str
    field_type: str
    primary_key: bool = False
    nullable: bool = True
    unique: bool = False
    indexed: bool = False
    foreign_key_target: str | None = None


@dataclass(frozen=True)
class DatabaseEntityRecord:
    """Extracted database table or ORM model."""

    table_name: str
    orm_source: str
    file_path: str
    fields: list[DatabaseField] = field(default_factory=list)
    indexes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DatabaseRelationshipRecord:
    """Entity relationship explicitly distinguishing declared vs. inferred edges."""

    source_table: str
    target_table: str
    relationship_type: str
    is_declared: bool
    evidence_detail: str


@dataclass
class DatabaseSchemaResult:
    """Complete extracted schema entities and relationships."""

    entities: list[DatabaseEntityRecord] = field(default_factory=list)
    relationships: list[DatabaseRelationshipRecord] = field(default_factory=list)


def _camel_to_snake(name: str) -> str:
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def _extract_sqlalchemy_entities(
    file_path: str,
    source_text: str,
) -> tuple[list[DatabaseEntityRecord], list[DatabaseRelationshipRecord]]:
    try:
        tree = ast.parse(source_text, filename=file_path)
    except SyntaxError:
        return [], []

    entities: list[DatabaseEntityRecord] = []
    relationships: list[DatabaseRelationshipRecord] = []

    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue

        table_name: str | None = None
        for stmt in node.body:
            if isinstance(stmt, ast.Assign):
                for tgt in stmt.targets:
                    if (
                        isinstance(tgt, ast.Name)
                        and tgt.id == "__tablename__"
                        and isinstance(stmt.value, ast.Constant)
                        and isinstance(stmt.value.value, str)
                    ):
                        table_name = stmt.value.value

        base_names = {ast.unparse(b).split(".")[-1] for b in node.bases}
        if table_name is None and not (base_names & {"Base", "Model", "DeclarativeBase"}):
            continue
        resolved_table = table_name or _camel_to_snake(node.name)

        fields: list[DatabaseField] = []
        indexes: list[str] = []

        for stmt in node.body:
            col_name: str | None = None
            call_node: ast.Call | None = None
            ann_type = ""

            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                col_name = stmt.target.id
                ann_type = ast.unparse(stmt.annotation)
                if isinstance(stmt.value, ast.Call):
                    call_node = stmt.value
            elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                tgt = stmt.targets[0]
                if isinstance(tgt, ast.Name) and isinstance(stmt.value, ast.Call):
                    col_name = tgt.id
                    call_node = stmt.value

            if not col_name or call_node is None:
                continue

            fn_name = (
                call_node.func.id
                if isinstance(call_node.func, ast.Name)
                else (call_node.func.attr if isinstance(call_node.func, ast.Attribute) else "")
            )
            if fn_name not in {"mapped_column", "Column"}:
                continue

            col_type = ann_type or "Any"
            fk_target: str | None = None
            for arg in call_node.args:
                if isinstance(arg, ast.Call):
                    arg_fn = (
                        arg.func.id
                        if isinstance(arg.func, ast.Name)
                        else (arg.func.attr if isinstance(arg.func, ast.Attribute) else "")
                    )
                    if (
                        arg_fn == "ForeignKey"
                        and arg.args
                        and isinstance(arg.args[0], ast.Constant)
                        and isinstance(arg.args[0].value, str)
                    ):
                        fk_target = arg.args[0].value
                elif isinstance(arg, ast.Name | ast.Attribute | ast.Call):
                    if not ann_type:
                        col_type = ast.unparse(arg)

            pk = False
            nullable = True
            unique = False
            indexed = False
            for kw in call_node.keywords:
                if kw.arg == "primary_key" and isinstance(kw.value, ast.Constant):
                    pk = bool(kw.value.value)
                    if pk:
                        nullable = False
                elif kw.arg == "nullable" and isinstance(kw.value, ast.Constant):
                    nullable = bool(kw.value.value)
                elif kw.arg == "unique" and isinstance(kw.value, ast.Constant):
                    unique = bool(kw.value.value)
                elif kw.arg == "index" and isinstance(kw.value, ast.Constant):
                    indexed = bool(kw.value.value)

            if indexed:
                indexes.append(col_name)

            fields.append(
                DatabaseField(
                    name=col_name,
                    field_type=col_type,
                    primary_key=pk,
                    nullable=nullable,
                    unique=unique,
                    indexed=indexed,
                    foreign_key_target=fk_target,
                )
            )
            if fk_target:
                target_table = fk_target.split(".", 1)[0]
                relationships.append(
                    DatabaseRelationshipRecord(
                        source_table=resolved_table,
                        target_table=target_table,
                        relationship_type="ONE_TO_MANY",
                        is_declared=True,
                        evidence_detail=f"SQLAlchemy ForeignKey('{fk_target}') on {file_path}",
                    )
                )

        if fields:
            entities.append(
                DatabaseEntityRecord(
                    table_name=resolved_table,
                    orm_source="SQLALCHEMY",
                    file_path=file_path,
                    fields=fields,
                    indexes=indexes,
                )
            )

    return entities, relationships


_PRISMA_MODEL_RE = re.compile(r"model\s+([A-Za-z_][A-Za-z0-9_]*)\s*\{([^}]*)\}", re.DOTALL)
_PRISMA_RELATION_RE = re.compile(
    r"@relation\s*\([^)]*fields:\s*\[([^\]]+)\][^)]*references:\s*\[([^\]]+)\]"
)


def _extract_prisma_entities(
    file_path: str,
    source_text: str,
) -> tuple[list[DatabaseEntityRecord], list[DatabaseRelationshipRecord]]:
    entities: list[DatabaseEntityRecord] = []
    relationships: list[DatabaseRelationshipRecord] = []

    for match in _PRISMA_MODEL_RE.finditer(source_text):
        model_name = match.group(1)
        body = match.group(2)
        map_match = re.search(r'@@map\(\s*"([^"]+)"\s*\)', body)
        table_name = map_match.group(1) if map_match else model_name

        fields: list[DatabaseField] = []
        indexes: list[str] = []

        for raw_line in body.splitlines():
            line = raw_line.split("//", 1)[0].strip()
            if not line:
                continue
            if line.startswith("@@index"):
                idx_m = re.search(r"\[([^\]]+)\]", line)
                if idx_m:
                    indexes.append(idx_m.group(1).strip())
                continue
            if line.startswith("@@"):
                continue

            parts = line.split()
            if len(parts) < 2:
                continue
            fname, ftype = parts[0], parts[1]
            rel_m = _PRISMA_RELATION_RE.search(line)
            if rel_m:
                target_model = ftype.rstrip("?[]")
                fk_field = rel_m.group(1).strip()
                relationships.append(
                    DatabaseRelationshipRecord(
                        source_table=table_name,
                        target_table=target_model,
                        relationship_type="ONE_TO_MANY",
                        is_declared=True,
                        evidence_detail=f"Prisma @relation(fields: [{fk_field}]) in {file_path}",
                    )
                )
                continue

            # Skip back-relation list fields (e.g., posts Post[])
            if ftype.endswith("[]") and not ftype.startswith(("String", "Int", "Float", "Boolean")):
                continue

            fields.append(
                DatabaseField(
                    name=fname,
                    field_type=ftype.rstrip("?"),
                    primary_key="@id" in line,
                    nullable=ftype.endswith("?"),
                    unique="@unique" in line,
                    indexed="@id" in line or "@unique" in line,
                )
            )

        if fields:
            entities.append(
                DatabaseEntityRecord(
                    table_name=table_name,
                    orm_source="PRISMA",
                    file_path=file_path,
                    fields=fields,
                    indexes=indexes,
                )
            )

    return entities, relationships


_SQL_CREATE_TABLE_RE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?([A-Za-z_][A-Za-z0-9_.]*)[`\"\]]?\s*\((.*?)\)\s*;",
    re.IGNORECASE | re.DOTALL,
)
_SQL_FK_RE = re.compile(
    r"FOREIGN\s+KEY\s*\(\s*[`\"\[]?([A-Za-z_][A-Za-z0-9_]*)[`\"\]]?\s*\)\s*REFERENCES\s+[`\"\[]?([A-Za-z_][A-Za-z0-9_.]*)[`\"\]]?",
    re.IGNORECASE,
)
_SQL_INLINE_REF_RE = re.compile(
    r"REFERENCES\s+[`\"\[]?([A-Za-z_][A-Za-z0-9_.]*)[`\"\]]?",
    re.IGNORECASE,
)


def _extract_sql_ddl_entities(
    file_path: str,
    source_text: str,
) -> tuple[list[DatabaseEntityRecord], list[DatabaseRelationshipRecord]]:
    entities: list[DatabaseEntityRecord] = []
    relationships: list[DatabaseRelationshipRecord] = []

    for match in _SQL_CREATE_TABLE_RE.finditer(source_text):
        table_name = match.group(1).split(".")[-1]
        body = match.group(2)
        fields: list[DatabaseField] = []
        indexes: list[str] = []

        # Split columns cleanly on top-level commas
        clauses = re.split(r",(?![^()]*\))", body)
        for raw_clause in clauses:
            clause = " ".join(raw_clause.strip().split())
            if not clause:
                continue
            upper = clause.upper()
            fk_m = _SQL_FK_RE.search(clause)
            if fk_m:
                relationships.append(
                    DatabaseRelationshipRecord(
                        source_table=table_name,
                        target_table=fk_m.group(2).split(".")[-1],
                        relationship_type="ONE_TO_MANY",
                        is_declared=True,
                        evidence_detail=f"SQL FOREIGN KEY ({fk_m.group(1)}) in {file_path}",
                    )
                )
                continue
            if upper.startswith(("PRIMARY KEY", "UNIQUE", "CONSTRAINT", "CHECK", "INDEX")):
                continue

            tokens = clause.split()
            if len(tokens) < 2:
                continue
            col_name = tokens[0].strip('`"[]')
            col_type = tokens[1]
            inline_ref = _SQL_INLINE_REF_RE.search(clause)
            fk_target = inline_ref.group(1).split(".")[-1] if inline_ref else None
            if fk_target:
                relationships.append(
                    DatabaseRelationshipRecord(
                        source_table=table_name,
                        target_table=fk_target,
                        relationship_type="ONE_TO_MANY",
                        is_declared=True,
                        evidence_detail=f"SQL REFERENCES {fk_target} on {col_name} in {file_path}",
                    )
                )
            fields.append(
                DatabaseField(
                    name=col_name,
                    field_type=col_type,
                    primary_key="PRIMARY KEY" in upper,
                    nullable="NOT NULL" not in upper and "PRIMARY KEY" not in upper,
                    unique="UNIQUE" in upper,
                    foreign_key_target=fk_target,
                )
            )

        if fields:
            entities.append(
                DatabaseEntityRecord(
                    table_name=table_name,
                    orm_source="SQL_DDL",
                    file_path=file_path,
                    fields=fields,
                    indexes=indexes,
                )
            )

    return entities, relationships


def _infer_unnamed_fk_relationships(
    entities: list[DatabaseEntityRecord],
    declared_rels: list[DatabaseRelationshipRecord],
) -> list[DatabaseRelationshipRecord]:
    """Heuristically infer missing FK edges from *_id / *Id columns not declared explicitly."""
    table_lookup: dict[str, str] = {}
    for ent in entities:
        lower = ent.table_name.lower()
        table_lookup[lower] = ent.table_name
        if lower.endswith("s") and len(lower) > 2:
            table_lookup[lower[:-1]] = ent.table_name
        else:
            table_lookup[f"{lower}s"] = ent.table_name

    declared_pairs = {(r.source_table.lower(), r.target_table.lower()) for r in declared_rels}
    inferred: list[DatabaseRelationshipRecord] = []

    for ent in entities:
        for fld in ent.fields:
            if fld.foreign_key_target:
                continue
            cand_stem: str | None = None
            if fld.name.lower().endswith("_id") and len(fld.name) > 3:
                cand_stem = fld.name[:-3].lower()
            elif fld.name.endswith("Id") and len(fld.name) > 2:
                cand_stem = fld.name[:-2].lower()

            if not cand_stem or cand_stem not in table_lookup:
                continue
            target_table = table_lookup[cand_stem]
            if target_table.lower() == ent.table_name.lower():
                continue
            pair = (ent.table_name.lower(), target_table.lower())
            if pair in declared_pairs:
                continue
            declared_pairs.add(pair)
            inferred.append(
                DatabaseRelationshipRecord(
                    source_table=ent.table_name,
                    target_table=target_table,
                    relationship_type="ONE_TO_MANY",
                    is_declared=False,
                    evidence_detail=(
                        f"Heuristic inference from column '{fld.name}' "
                        f"matching entity '{target_table}'"
                    ),
                )
            )
    return inferred


def extract_database_schema(
    *,
    repo_root: Path,
    indexed_files: list[IndexedFile],
) -> DatabaseSchemaResult:
    """Extract database entities and declared vs. inferred ER relationships statically."""
    entities: list[DatabaseEntityRecord] = []
    declared_rels: list[DatabaseRelationshipRecord] = []

    for item in indexed_files:
        if item.is_ignored or item.is_binary or item.size_bytes > 512_000:
            continue
        if item.language not in {"Python", "Prisma", "SQL"}:
            continue
        try:
            content = (repo_root / item.path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        if item.language == "Python":
            ents, rels = _extract_sqlalchemy_entities(item.path, content)
        elif item.language == "Prisma":
            ents, rels = _extract_prisma_entities(item.path, content)
        else:
            ents, rels = _extract_sql_ddl_entities(item.path, content)

        entities.extend(ents)
        declared_rels.extend(rels)

    inferred_rels = _infer_unnamed_fk_relationships(entities, declared_rels)
    return DatabaseSchemaResult(
        entities=entities,
        relationships=declared_rels + inferred_rels,
    )


def entity_to_dict(entity: DatabaseEntityRecord) -> list[dict[str, Any]]:
    """Serialize DatabaseField list to JSON-friendly list of dicts."""
    return [
        {
            "name": f.name,
            "field_type": f.field_type,
            "primary_key": f.primary_key,
            "nullable": f.nullable,
            "unique": f.unique,
            "indexed": f.indexed,
            "foreign_key_target": f.foreign_key_target,
        }
        for f in entity.fields
    ]
