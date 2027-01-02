"""Stage 11B.11 unit tests for B5 evidence-grounded Copilot and false-premise handling."""

from __future__ import annotations

from ai_core.copilot_agent import CopilotAgentInput, run_copilot_agent
from ai_core.embeddings import (
    SOURCE_CONFIG,
    SOURCE_DOCS,
    SOURCE_EXAMPLE,
    SOURCE_GENERATED,
    SOURCE_HISTORICAL,
    SOURCE_IMPLEMENTATION,
    SOURCE_MANIFEST,
    SOURCE_TEST,
    classify_source_type,
    embed_text_deterministic,
    extract_query_profile,
    rank_chunks_hybrid,
)


def _chunk(
    path: str, start: int, end: int, snippet: str, sym: str | None = None
) -> dict[str, object]:
    return {
        "file_path": path,
        "start_line": start,
        "end_line": end,
        "symbol_name": sym,
        "snippet": snippet,
        "embedding": embed_text_deterministic(snippet),
    }


def test_source_type_classification_covers_all_categories() -> None:
    assert classify_source_type("src/app/service.py") == SOURCE_IMPLEMENTATION
    assert classify_source_type("tests/test_auth.py") == SOURCE_TEST
    assert classify_source_type("README.md") == SOURCE_DOCS
    assert classify_source_type(".circleci/config.yml") == SOURCE_CONFIG
    assert classify_source_type("recipes/auth/index.ts") == SOURCE_EXAMPLE
    assert classify_source_type("dist/bundle.min.js") == SOURCE_GENERATED
    assert classify_source_type("Pipfile.lock") == SOURCE_MANIFEST
    assert classify_source_type("HISTORY.md") == SOURCE_HISTORICAL


def test_technical_proper_nouns_do_not_split_into_db_or_open_fragments() -> None:
    prof_mongo = extract_query_profile(
        "Which Kubernetes Helm chart provisions MongoDB replica sets?", "microblog"
    )
    cg_mongo = next(c for c in prof_mongo["concept_groups"] if c["concept"] == "mongodb")
    assert cg_mongo["is_technical"] is True
    assert "db" not in cg_mongo["variants"]
    assert "mongodb" in cg_mongo["variants"]

    prof_otel = extract_query_profile(
        "How does Polka configure OpenTelemetry Jaeger exporters inside onError?", "polka"
    )
    cg_otel = next(c for c in prof_otel["concept_groups"] if c["concept"] == "opentelemetry")
    assert cg_otel["is_technical"] is True
    assert "open" not in cg_otel["variants"]

    # Generic terms are tagged, NOT blacklisted
    assert "configure" in prof_otel["content_tokens"]
    cg_cfg = next(c for c in prof_otel["concept_groups"] if c["concept"] == "configure")
    assert cg_cfg["is_generic_action"] is True


def test_generic_vocabulary_remains_answerable_when_real_implementation_matches() -> None:
    chunks = [
        _chunk(
            "app/auth/forms.py",
            20,
            30,
            "class RegistrationForm:\n"
            "    def validate_username(self, username):\n"
            "        return query_user_records(username)",
            "RegistrationForm.validate_username",
        ),
    ]
    out = run_copilot_agent(
        CopilotAgentInput(
            question="How does RegistrationForm validate_username check user records?",
            project_name="microblog",
            chunks=chunks,
            file_line_bounds={"app/auth/forms.py": 40},
            allow_code_egress=False,
        )
    )
    assert out.evidence_state == "SUFFICIENT_EVIDENCE"
    assert out.response_state == "ANSWERED"
    assert out.provider == "LOCAL_EXTRACTIVE"
    assert out.egress_used is False
    assert any(c.file_path == "app/auth/forms.py" for c in out.citations)


def test_docs_history_and_ci_config_cannot_confirm_runtime_false_premise() -> None:
    chunks = [
        _chunk(
            "session/memory.js",
            1,
            20,
            "function MemoryStore() { this.sessions = {}; }",
            "MemoryStore",
        ),
        _chunk(
            "README.md",
            100,
            120,
            "Compatible external stores include DynamoDB Global Tables "
            "and PostgreSQL Prisma adapters.",
            None,
        ),
        _chunk("HISTORY.md", 1, 15, "Added global option notes.", None),
        _chunk(
            "test/support/sync-store.js",
            1,
            10,
            "function SyncStore() { return new MemoryStore(); }",
            "SyncStore",
        ),
    ]
    bounds = {
        "session/memory.js": 40,
        "README.md": 200,
        "HISTORY.md": 50,
        "test/support/sync-store.js": 20,
    }
    out = run_copilot_agent(
        CopilotAgentInput(
            question="Where does MemoryStore sync records with DynamoDB Global Tables?",
            project_name="session",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert out.evidence_state == "INSUFFICIENT_EVIDENCE"
    assert out.response_state == "INSUFFICIENT_EVIDENCE"
    assert out.citations == []
    assert "non-implementation docs/history" in out.content
    assert "does NOT confirm the unsupported premise" in out.content


def test_implementation_outranks_test_and_example_for_runtime_queries() -> None:
    chunks = [
        _chunk(
            "tests/test_profile.py",
            1,
            10,
            "def _register_user(client): return client.post('/register')",
            "_register_user",
        ),
        _chunk(
            "recipes/auth/example.py",
            1,
            10,
            "def register_user(data): return data",
            "register_user",
        ),
        _chunk(
            "conduit/user/views.py",
            1,
            10,
            "def register_user(email, password): return save_user(email, password)",
            "register_user",
        ),
    ]
    q = "How does register_user work?"
    ranked = rank_chunks_hybrid(
        query=q,
        query_embedding=embed_text_deterministic(q),
        candidates=chunks,
        top_k=3,
        project_name="flask-realworld",
    )
    assert ranked[0]["file_path"] == "conduit/user/views.py"
    assert ranked[0]["source_type"] == SOURCE_IMPLEMENTATION


def test_ambiguous_and_unsupported_capability_states() -> None:
    chunks = [_chunk("src/app.py", 1, 10, "def main(): return 'ok'", "main")]
    bounds = {"src/app.py": 10}

    amb = run_copilot_agent(
        CopilotAgentInput(
            question="Show process",
            project_name="demo",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert amb.response_state == "AMBIGUOUS_QUERY"
    assert amb.citations == []
    assert amb.provider == "LOCAL_EXTRACTIVE"

    unsup = run_copilot_agent(
        CopilotAgentInput(
            question="Run the live server and deploy to production AWS?",
            project_name="demo",
            chunks=chunks,
            file_line_bounds=bounds,
            allow_code_egress=False,
        )
    )
    assert unsup.response_state == "UNSUPPORTED_CAPABILITY"
    assert unsup.citations == []
    assert "static, read-only" in unsup.content


def test_entity_anchored_false_premise_rw_mb_05_and_rw_kr_04() -> None:
    mb_chunks = [
        _chunk(
            "app/models.py",
            19,
            51,
            "class SearchableMixin:\n    def after_commit(cls, session): pass",
            "SearchableMixin",
        ),
        _chunk(
            "app/auth/forms.py", 20, 30, "def validate_username(self, u): pass", "validate_username"
        ),
    ]
    out_mb = run_copilot_agent(
        CopilotAgentInput(
            question="How does Keycloak validate SAML assertions inside SearchableMixin?",
            project_name="microblog",
            chunks=mb_chunks,
            file_line_bounds={"app/models.py": 60, "app/auth/forms.py": 40},
            allow_code_egress=False,
        )
    )
    assert out_mb.evidence_state == "INSUFFICIENT_EVIDENCE"
    assert out_mb.citations == []

    kr_chunks = [
        _chunk(
            "src/utils.ts",
            10,
            35,
            "export function createParameterValidationMiddleware(schema) "
            "{ return (ctx, next) => next(); }",
            "createParameterValidationMiddleware",
        ),
        _chunk(
            "src/router.ts", 1, 20, "export function match(path, query) { return query; }", "match"
        ),
    ]
    out_kr = run_copilot_agent(
        CopilotAgentInput(
            question="How does createParameterValidationMiddleware query Snowflake warehouses?",
            project_name="koa-router",
            chunks=kr_chunks,
            file_line_bounds={"src/utils.ts": 50, "src/router.ts": 30},
            allow_code_egress=False,
        )
    )
    assert out_kr.evidence_state == "INSUFFICIENT_EVIDENCE"
    assert out_kr.citations == []


def test_metadata_query_prioritizes_entrypoints_over_dotfiles_and_examples() -> None:
    bounds = {
        ".flaskenv": 3,
        ".gitignore": 20,
        "examples/demo/index.js": 20,
        "app/__init__.py": 60,
        "microblog.py": 15,
    }
    out = run_copilot_agent(
        CopilotAgentInput(
            question="List the files inside this repository structure.",
            project_name="microblog",
            chunks=[],
            file_line_bounds=bounds,
            structural_context={
                "languages": ["Python"],
                "entrypoints": [
                    {"file_path": "app/__init__.py", "category": "CONFIRMED_APP"},
                    {"file_path": "microblog.py", "category": "PROBABLE_APP"},
                ],
            },
            allow_code_egress=False,
        )
    )
    assert out.response_state == "ANSWERED"
    cited = [c.file_path for c in out.citations]
    assert cited[0] == "app/__init__.py"
    assert ".flaskenv" not in cited[:2]
    assert "examples/demo/index.js" not in cited[:2]

    # Explicit dotfile request still honors dotfiles
    dot_out = run_copilot_agent(
        CopilotAgentInput(
            question="List the .flaskenv dotfile structure.",
            project_name="microblog",
            chunks=[],
            file_line_bounds=bounds,
            structural_context={"languages": ["Python"]},
            allow_code_egress=False,
        )
    )
    assert any(c.file_path.startswith(".") for c in dot_out.citations)


def test_structural_endpoint_and_model_listing_routes_to_metadata() -> None:
    bounds = {"src/app.py": 40, "src/models.py": 30}
    chunks = [
        _chunk(
            "src/app.py", 1, 20, "@app.get('/items')\ndef list_items(): return []", "list_items"
        ),
        _chunk("src/models.py", 1, 20, "class Item:\n    id = 1", "Item"),
    ]
    out = run_copilot_agent(
        CopilotAgentInput(
            question="Which endpoints and database models exist in this repository?",
            project_name="demo",
            chunks=chunks,
            file_line_bounds=bounds,
            structural_context={
                "languages": ["Python"],
                "api_endpoints": [{"http_method": "GET", "route_path": "/items"}],
                "database_entities": [{"table_name": "items"}],
            },
            allow_code_egress=False,
        )
    )
    assert out.query_intent == "REPO_METADATA"
    assert out.response_state == "ANSWERED"
    assert len(out.citations) >= 1
    assert "GET /items" in out.content
    assert "items" in out.content

    # False-premise query naming absent external tech must STILL abstain
    fp_out = run_copilot_agent(
        CopilotAgentInput(
            question="Which PostgreSQL Prisma schema stores active browser sessions?",
            project_name="demo",
            chunks=chunks,
            file_line_bounds=bounds,
            structural_context={"languages": ["Python"]},
            allow_code_egress=False,
        )
    )
    assert fp_out.evidence_state == "INSUFFICIENT_EVIDENCE"
    assert fp_out.citations == []
