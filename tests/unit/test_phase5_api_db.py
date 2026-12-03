"""Unit tests for Phase 5 API route extraction, OpenAPI/Markdown, and DB schema extraction."""

from __future__ import annotations

from pathlib import Path

from analysis_core.ingestion.indexer import index_repository
from analysis_core.intelligence.api_extractor import (
    build_markdown_api_docs,
    build_openapi_spec,
    extract_api_endpoints,
)
from analysis_core.intelligence.db_extractor import extract_database_schema


def test_api_extractor_across_fastapi_nextjs_nestjs_and_express(tmp_path: Path) -> None:
    repo = tmp_path / "api_repo"
    (repo / "backend").mkdir(parents=True)
    (repo / "web" / "src" / "app" / "api" / "health").mkdir(parents=True)
    (repo / "nest").mkdir(parents=True)
    (repo / "express").mkdir(parents=True)

    (repo / "backend" / "orders.py").write_text(
        (
            'from fastapi import APIRouter, Depends\n'
            'router = APIRouter(prefix="/orders")\n'
            'def get_current_user(): pass\n'
            '@router.post("/create")\n'
            'def create_order(payload: dict, user=Depends(get_current_user)) -> dict:\n'
            '    return {}\n'
        ),
        encoding="utf-8",
    )
    (repo / "web" / "src" / "app" / "api" / "health" / "route.ts").write_text(
        "export async function GET() { return Response.json({ ok: true }); }\n",
        encoding="utf-8",
    )
    (repo / "nest" / "users.controller.ts").write_text(
        (
            '@Controller("users")\n'
            '@UseGuards(JwtAuthGuard)\n'
            'export class UsersController {\n'
            '  @Get(":id")\n'
            '  findOne() { return null; }\n'
            '}\n'
        ),
        encoding="utf-8",
    )
    (repo / "express" / "items.js").write_text(
        'router.delete("/items/:id", requireAuth, deleteItem);\n',
        encoding="utf-8",
    )

    indexed = index_repository(repo)
    endpoints = extract_api_endpoints(repo_root=repo, indexed_files=indexed.files)
    by_route = {(ep.http_method, ep.route_path): ep for ep in endpoints}

    assert ("POST", "/orders/create") in by_route
    assert by_route[("POST", "/orders/create")].auth_detected is True
    assert by_route[("POST", "/orders/create")].confidence >= 0.9

    assert ("GET", "/api/health") in by_route
    assert ("GET", "/users/:id") in by_route
    assert by_route[("GET", "/users/:id")].auth_detected is True
    assert ("DELETE", "/items/:id") in by_route
    assert by_route[("DELETE", "/items/:id")].auth_detected is True

    spec = build_openapi_spec("Demo API", endpoints)
    assert spec["openapi"] == "3.1.0"
    assert "/orders/create" in spec["paths"]

    md = build_markdown_api_docs("Demo API", endpoints)
    assert "| `POST` | `/orders/create`" in md


def test_db_extractor_distinguishes_declared_and_inferred_relationships(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "db_repo"
    repo.mkdir()

    (repo / "models.py").write_text(
        (
            "from sqlalchemy import ForeignKey, String\n"
            "from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column\n"
            "class Base(DeclarativeBase): pass\n"
            "class User(Base):\n"
            '    __tablename__ = "users"\n'
            "    id: Mapped[int] = mapped_column(primary_key=True)\n"
            "    email: Mapped[str] = mapped_column(String(200), unique=True)\n"
            "class Order(Base):\n"
            '    __tablename__ = "orders"\n'
            "    id: Mapped[int] = mapped_column(primary_key=True)\n"
            '    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))\n'
            "class Invoice(Base):\n"
            '    __tablename__ = "invoices"\n'
            "    id: Mapped[int] = mapped_column(primary_key=True)\n"
            "    order_id: Mapped[int] = mapped_column(nullable=False)\n"
        ),
        encoding="utf-8",
    )
    (repo / "schema.prisma").write_text(
        (
            "model Workspace {\n"
            "  id String @id\n"
            "  name String\n"
            "}\n"
            "model Project {\n"
            "  id String @id\n"
            "  workspaceId String\n"
            "  workspace Workspace @relation(fields: [workspaceId], references: [id])\n"
            "}\n"
        ),
        encoding="utf-8",
    )
    (repo / "audit.sql").write_text(
        (
            "CREATE TABLE audit_events (\n"
            "  id INT PRIMARY KEY,\n"
            "  user_id INT REFERENCES users(id)\n"
            ");\n"
        ),
        encoding="utf-8",
    )

    indexed = index_repository(repo)
    schema = extract_database_schema(repo_root=repo, indexed_files=indexed.files)
    tables = {e.table_name: e for e in schema.entities}
    assert {"users", "orders", "invoices", "Workspace", "Project", "audit_events"} <= set(tables)

    declared = [r for r in schema.relationships if r.is_declared]
    inferred = [r for r in schema.relationships if not r.is_declared]

    assert any(r.source_table == "orders" and r.target_table == "users" for r in declared)
    assert any(r.source_table == "Project" and r.target_table == "Workspace" for r in declared)
    assert any(r.source_table == "audit_events" and r.target_table == "users" for r in declared)

    # invoices.order_id has no ForeignKey -> heuristically inferred!
    assert any(
        r.source_table == "invoices" and r.target_table == "orders" and r.is_declared is False
        for r in inferred
    )
