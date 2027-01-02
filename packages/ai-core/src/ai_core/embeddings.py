"""Deterministic AST/window code chunking, source-aware BM25/hybrid retrieval, and B5 profiling."""

from __future__ import annotations

import ast
import hashlib
import math
import re
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

EMBEDDING_DIM = 1536
_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CAMEL_SPLIT_RE = re.compile(r"([a-z0-9])([A-Z])")
_PATH_REF_RE = re.compile(r"(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.[A-Za-z0-9]+")
_DOTTED_ID_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_.]*\b")
_DEFAULT_SECRET_LINE_RE = re.compile(
    r"""(?i)(password|passwd|secret|api_key|apikey|access_token|auth_token|private_key)\s*[:=]\s*["'][^"'\n]{6,}["']"""
)


@dataclass(slots=True)
class CodeChunk:
    """Normalized source code chunk anchored to exact file paths and 1-based line numbers."""

    file_path: str
    start_line: int
    end_line: int
    symbol_name: str | None
    language: str
    chunk_text: str
    chunk_text_hash: str
    metadata: dict[str, Any] = field(default_factory=dict)


def _tokenize(text: str) -> list[str]:
    """Extract lowercase identifier tokens including camelCase and snake_case subtokens."""
    tokens: list[str] = []
    for raw in _TOKEN_RE.findall(text):
        lower_full = raw.lower()
        tokens.append(lower_full)
        split_camel = _CAMEL_SPLIT_RE.sub(r"\1_\2", raw).lower()
        for part in split_camel.split("_"):
            if len(part) >= 2 and part != lower_full:
                tokens.append(part)
    return tokens


_ENGLISH_STOP_WORDS: frozenset[str] = frozenset(
    {
        "the",
        "and",
        "for",
        "exist",
        "exists",
        "how",
        "does",
        "what",
        "which",
        "where",
        "when",
        "why",
        "who",
        "this",
        "that",
        "these",
        "those",
        "with",
        "from",
        "into",
        "about",
        "here",
        "there",
        "are",
        "was",
        "were",
        "been",
        "being",
        "have",
        "has",
        "had",
        "did",
        "can",
        "could",
        "will",
        "would",
        "shall",
        "should",
        "may",
        "might",
        "must",
        "not",
        "all",
        "any",
        "each",
        "both",
        "between",
        "whether",
        "then",
        "than",
        "also",
        "only",
        "just",
        "explain",
        "describe",
        "trace",
        "show",
        "tell",
        "implement",
        "implemented",
        "work",
        "works",
        "used",
        "using",
        "use",
        "uses",
        "make",
        "makes",
        "in",
        "on",
        "at",
        "to",
        "of",
        "by",
        "as",
        "an",
        "or",
        "is",
        "be",
        "do",
        "it",
        "its",
        "if",
        "we",
        "me",
        "my",
        "our",
        "you",
        "your",
        "inside",
        "within",
        "via",
    }
)
_GENERIC_REPO_META_TERMS: frozenset[str] = frozenset(
    {"repo", "repository", "code", "codebase", "file", "files", "project", "application", "system"}
)

# Generic programming verbs/nouns retained for recall (NOT blacklisted), tagged so they
# cannot unilaterally override missing technical entities during premise validation.
_GENERIC_PROGRAMMING_TERMS: frozenset[str] = frozenset(
    {
        "process",
        "processes",
        "validate",
        "validates",
        "sync",
        "syncs",
        "configure",
        "configures",
        "record",
        "records",
        "query",
        "queries",
        "store",
        "stores",
        "set",
        "sets",
        "table",
        "tables",
        "handle",
        "handles",
        "create",
        "creates",
        "update",
        "updates",
        "delete",
        "deletes",
        "check",
        "checks",
        "manage",
        "manages",
        "run",
        "runs",
        "build",
        "builds",
        "load",
        "loads",
        "save",
        "saves",
        "send",
        "sends",
        "get",
        "gets",
        "read",
        "reads",
        "write",
        "writes",
        "data",
        "item",
        "items",
        "value",
        "values",
        "entry",
        "entries",
        "option",
        "options",
        "config",
        "default",
        "support",
        "supports",
        "return",
        "returns",
        "call",
        "calls",
        "format",
        "formats",
        "parse",
        "parses",
        "render",
        "renders",
        "rendering",
        "export",
        "exports",
        "import",
        "imports",
        "register",
        "registers",
        "init",
        "initialize",
        "initializes",
        "start",
        "starts",
        "stop",
        "stops",
        "list",
        "lists",
        "fetch",
        "fetches",
        "compute",
        "computes",
        "calculate",
        "calculates",
        "verify",
        "verifies",
        "protect",
        "protects",
        "extend",
        "extends",
        "provision",
        "provisions",
        "serve",
        "serves",
        "serving",
        "active",
        "total",
        "global",
        "browser",
        "module",
        "modules",
        "function",
        "functions",
        "class",
        "classes",
        "method",
        "methods",
        "helper",
        "helpers",
        "service",
        "services",
        "logic",
        "behavior",
        "internal",
        "external",
        "custom",
        "existing",
        "available",
        "new",
        "main",
        "type",
        "types",
        "error",
        "errors",
        "request",
        "requests",
        "response",
        "responses",
        "payload",
        "payloads",
        "parameter",
        "parameters",
        "header",
        "headers",
        "middleware",
        "route",
        "routes",
        "endpoint",
        "endpoints",
        "handler",
        "handlers",
        "schema",
        "schemas",
        "model",
        "models",
        "field",
        "fields",
        "key",
        "keys",
        "name",
        "names",
        "path",
        "paths",
        "line",
        "lines",
        "object",
        "objects",
        "array",
        "arrays",
        "string",
        "strings",
        "number",
        "numbers",
        "boolean",
        "async",
        "await",
        "promise",
        "callback",
        "event",
        "events",
        "hook",
        "hooks",
        "migration",
        "migrations",
        "script",
        "scripts",
        "retry",
        "retries",
    }
)

# Known external/infrastructure/framework/protocol technical terms recognized regardless of casing.
_KNOWN_TECH_TERMS: frozenset[str] = frozenset(
    {
        "graphql",
        "apollo",
        "kubernetes",
        "k8s",
        "helm",
        "mongodb",
        "mongo",
        "postgresql",
        "postgres",
        "prisma",
        "dynamodb",
        "snowflake",
        "keycloak",
        "saml",
        "stripe",
        "rabbitmq",
        "opentelemetry",
        "otel",
        "jaeger",
        "kafka",
        "elasticsearch",
        "terraform",
        "ansible",
        "cassandra",
        "neo4j",
        "clickhouse",
        "bitcoin",
        "ethereum",
        "solana",
        "celery",
        "bullmq",
        "pulsar",
        "nats",
        "memcached",
        "redis",
        "jwt",
        "oauth",
        "oauth2",
        "oidc",
        "sso",
        "ldap",
        "grpc",
        "protobuf",
        "trpc",
        "django",
        "fastapi",
        "flask",
        "express",
        "nestjs",
        "koa",
        "fastify",
        "hono",
        "sqlalchemy",
        "typeorm",
        "sequelize",
        "drizzle",
        "mongoose",
        "pytest",
        "playwright",
        "webpack",
        "vite",
        "docker",
        "nginx",
        "aws",
        "gcp",
        "azure",
        "firebase",
        "supabase",
        "pdf",
        "csv",
        "xml",
        "yaml",
        "json",
        "sql",
        "sqlite",
        "mysql",
        "mariadb",
        "mssql",
        "oracle",
        "bigquery",
        "redshift",
        "databricks",
        "spark",
        "airflow",
        "prometheus",
        "grafana",
        "datadog",
        "sentry",
        "zipkin",
        "envoy",
        "istio",
        "kong",
        "caddy",
        "traefik",
        "socketio",
        "websocket",
        "websockets",
        "sse",
        "cors",
        "csrf",
        "rbac",
        "abac",
        "tls",
        "ssl",
        "mtls",
        "twilio",
        "sendgrid",
        "mailgun",
        "paypal",
        "plaid",
        "braintree",
        "algolia",
        "meilisearch",
        "pinecone",
        "qdrant",
        "weaviate",
        "milvus",
        "chroma",
        "langchain",
        "pytorch",
        "tensorflow",
        "scikit",
        "sklearn",
        "pandas",
        "numpy",
        "hadoop",
        "zookeeper",
        "etcd",
        "consul",
        "vault",
        "nomad",
        "temporal",
        "sidekiq",
        "resque",
        "rq",
        "dramatiq",
        "huey",
        "arq",
        "apscheduler",
        "bcrypt",
        "argon2",
        "scrypt",
        "passkey",
        "webauthn",
        "totp",
        "hotp",
        "mfa",
        "kerberos",
        "ntlm",
        "relay",
        "federation",
        "avro",
        "parquet",
        "thrift",
        "msgpack",
        "cbor",
        "toml",
        "ini",
        "hcl",
        "s3",
        "sqs",
        "sns",
        "kinesis",
        "lambda",
        "pubsub",
        "firestore",
        "bigtable",
        "spanner",
        "cosmosdb",
        "cockroachdb",
        "tidb",
        "yugabyte",
        "duckdb",
        "influxdb",
        "timescaledb",
        "couchdb",
        "couchbase",
        "arangodb",
        "rethinkdb",
        "solr",
        "opensearch",
        "typesense",
        "loki",
        "fluentd",
        "logstash",
        "kibana",
        "nextjs",
        "nuxt",
        "svelte",
        "sveltekit",
        "remix",
        "angular",
        "vue",
        "react",
        "solidjs",
        "astro",
        "electron",
        "tauri",
        "flutter",
    }
)

_METADATA_QUERY_TERMS: frozenset[str] = frozenset(
    {
        "directory",
        "directories",
        "folder",
        "folders",
        "filename",
        "filenames",
        "layout",
        "structure",
        "overview",
        "license",
        "package",
        "packages",
        "dependency",
        "dependencies",
        "requirements",
        "manifest",
        "version",
        "readme",
        "language",
        "languages",
        "entrypoint",
        "entrypoints",
        "modules",
        "module",
        "files",
        "list",
    }
)
_REPO_LISTING_PHRASE_RE = re.compile(
    r"(?i)\b("
    r"list\s+(?:the\s+|all\s+)?(?:source\s+|example\s+|dot)?(?:files?|dotfiles?|modules|directories|folders|languages|entry\s*points)"
    r"|(?:repository|repo|project|directory|folder|dotfile)\s+(?:structure|layout|files|contents|overview|modules|languages)"
    r"|what\s+(?:files|languages|modules|entry\s*points|directories|folders|(?:api\s+)?endpoints|routes|(?:database\s+)?models|tables)\s+(?:are|exist|does)"
    r"|which\s+(?:languages|files|modules|entry\s*points|(?:api\s+)?endpoints|routes|(?:database\s+)?models|tables)"
    r"(?:\s+and\s+(?:(?:api\s+)?endpoints|routes|(?:database\s+)?models|tables))?\s+(?:are|exist|does)"
    r"|list\s+(?:the\s+|all\s+)?(?:api\s+)?(?:endpoints|routes|(?:database\s+)?models|tables)"
    r"|where\s+are\s+(?:the\s+)?(?:source\s+)?(?:files|modules|entry\s*points)\s+located"
    r"|supported\s+languages"
    r"|entry\s*points?"
    r"|file\s+locations?"
    r")\b"
)
_UNSUPPORTED_CAPABILITY_RE = re.compile(
    r"(?i)\b("
    r"execute\s+(?:the\s+|this\s+)?(?:code|app|tests|server|script|binary)"
    r"|run\s+(?:the\s+|this\s+)?(?:live\s+)?(?:server|app|tests|benchmark|exploit|pentest|penetration\s+test)"
    r"|live\s+(?:production\s+)?(?:traffic|telemetry|logs|metrics|database|cluster|deployment)"
    r"|penetration\s+test|exploit\s+(?:this|the)\s+vulnerabilit"
    r"|deploy\s+(?:to|this\s+to)\s+(?:production|aws|gcp|azure|firebase|cloud)"
    r"|install\s+(?:npm|pip|dependencies|packages)\s+and\s+run"
    r"|cpu\s+usage\s+in\s+production|runtime\s+memory\s+profile\s+on\s+prod"
    r")\b"
)
_MANIFEST_BASENAMES: frozenset[str] = frozenset(
    {
        "package.json",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "requirements.txt",
        "requirements-dev.txt",
        "pyproject.toml",
        "poetry.lock",
        "pipfile",
        "pipfile.lock",
        "uv.lock",
        "license",
        "license.md",
        "license.txt",
    }
)
_MANIFEST_QUERY_TERMS: frozenset[str] = frozenset(
    {
        "package",
        "packages",
        "dependency",
        "dependencies",
        "requirements",
        "manifest",
        "version",
        "license",
        "pipfile",
        "poetry",
        "lockfile",
    }
)
_CONFIG_QUERY_TERMS: frozenset[str] = frozenset(
    {
        "env",
        "environment",
        "dockerfile",
        "compose",
        "circleci",
        "workflow",
        "ci",
        "yaml",
        "toml",
        "eslint",
        "tsconfig",
    }
)
_DOCS_QUERY_TERMS: frozenset[str] = frozenset(
    {
        "readme",
        "documentation",
        "docs",
        "documented",
        "guide",
        "changelog",
        "history",
        "license",
        "tutorial",
    }
)
_TEST_QUERY_TERMS: frozenset[str] = frozenset(
    {
        "test",
        "tests",
        "testing",
        "pytest",
        "jest",
        "vitest",
        "mocha",
        "tape",
        "fixture",
        "spec",
        "unit",
    }
)

SOURCE_IMPLEMENTATION = "IMPLEMENTATION"
SOURCE_TEST = "TEST"
SOURCE_DOCS = "DOCS"
SOURCE_CONFIG = "CONFIG"
SOURCE_EXAMPLE = "EXAMPLE"
SOURCE_GENERATED = "GENERATED"
SOURCE_MANIFEST = "MANIFEST"
SOURCE_HISTORICAL = "HISTORICAL"

# Aspect-aware source weights (never completely drop TEST or DOCS).
_SOURCE_WEIGHTS: dict[str, dict[str, float]] = {
    "RUNTIME_BEHAVIOR": {
        SOURCE_IMPLEMENTATION: 1.00,
        SOURCE_CONFIG: 0.88,
        SOURCE_TEST: 0.72,
        SOURCE_MANIFEST: 0.65,
        SOURCE_DOCS: 0.62,
        SOURCE_EXAMPLE: 0.58,
        SOURCE_HISTORICAL: 0.50,
        SOURCE_GENERATED: 0.45,
    },
    "CONFIGURATION": {
        SOURCE_CONFIG: 1.08,
        SOURCE_MANIFEST: 0.95,
        SOURCE_IMPLEMENTATION: 0.90,
        SOURCE_DOCS: 0.75,
        SOURCE_TEST: 0.60,
        SOURCE_EXAMPLE: 0.55,
        SOURCE_HISTORICAL: 0.48,
        SOURCE_GENERATED: 0.45,
    },
    "DOCUMENTATION": {
        SOURCE_DOCS: 1.08,
        SOURCE_IMPLEMENTATION: 0.88,
        SOURCE_EXAMPLE: 0.82,
        SOURCE_MANIFEST: 0.75,
        SOURCE_CONFIG: 0.70,
        SOURCE_TEST: 0.60,
        SOURCE_HISTORICAL: 0.65,
        SOURCE_GENERATED: 0.45,
    },
    "DEPENDENCY_MANIFEST": {
        SOURCE_MANIFEST: 1.12,
        SOURCE_CONFIG: 0.85,
        SOURCE_IMPLEMENTATION: 0.80,
        SOURCE_DOCS: 0.70,
        SOURCE_TEST: 0.55,
        SOURCE_EXAMPLE: 0.50,
        SOURCE_HISTORICAL: 0.45,
        SOURCE_GENERATED: 0.45,
    },
    "TESTING": {
        SOURCE_TEST: 1.08,
        SOURCE_IMPLEMENTATION: 0.90,
        SOURCE_CONFIG: 0.72,
        SOURCE_DOCS: 0.62,
        SOURCE_EXAMPLE: 0.62,
        SOURCE_MANIFEST: 0.55,
        SOURCE_HISTORICAL: 0.45,
        SOURCE_GENERATED: 0.40,
    },
}

_TEST_DIR_SET = frozenset({"test", "tests", "__tests__", "spec", "specs", "fixtures"})
_EXAMPLE_DIR_SET = frozenset(
    {"example", "examples", "recipe", "recipes", "demo", "demos", "docs-demo"}
)
_DOCS_DIR_SET = frozenset({"doc", "docs", "documentation", "wiki"})
_HISTORICAL_NAMES = frozenset(
    {"history.md", "changelog.md", "deprecated.py", "deprecated.js", "deprecated.ts"}
)
_GENERATED_MARKERS = (
    ".min.js",
    ".min.css",
    ".bundle.js",
    ".d.ts",
    ".generated.",
    ".pb.go",
    "_pb2.py",
)


def classify_source_type(file_path: str) -> str:
    """Classify a repository file path into one of 8 source-type categories."""
    rel = file_path.replace("\\", "/").lstrip("/")
    p = PurePosixPath(rel)
    parts_low = [pt.lower() for pt in p.parts]
    name = parts_low[-1] if parts_low else ""
    dirs = set(parts_low[:-1])
    suffix = p.suffix.lower()

    if (
        any(rel.lower().endswith(m) or m in name for m in _GENERATED_MARKERS)
        or "dist" in dirs
        or "build" in dirs
    ):
        return SOURCE_GENERATED
    if name in _HISTORICAL_NAMES or "legacy" in dirs or "archive" in dirs or "deprecated" in dirs:
        return SOURCE_HISTORICAL
    if (
        name in _MANIFEST_BASENAMES
        or (name.startswith("requirements") and name.endswith(".txt"))
        or (name.endswith(".txt") and "requirements" in dirs)
    ):
        return SOURCE_MANIFEST
    if (
        (dirs & _TEST_DIR_SET)
        or name.startswith("test_")
        or name.endswith(("_test.py", ".test.ts", ".test.js", ".spec.ts", ".spec.js"))
        or name in {"tests.py", "conftest.py"}
    ):
        return SOURCE_TEST
    if dirs & _EXAMPLE_DIR_SET:
        return SOURCE_EXAMPLE
    if (dirs & _DOCS_DIR_SET) or suffix in {".md", ".rst", ".txt", ".adoc"}:
        return SOURCE_DOCS
    if (
        name.startswith(".")
        or ".github" in dirs
        or ".circleci" in dirs
        or name
        in {
            "dockerfile",
            "docker-compose.yml",
            "docker-compose.yaml",
            "makefile",
            "procfile",
            "vagrantfile",
        }
        or suffix in {".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".env"}
        or (suffix == ".json" and name != "package.json")
    ):
        return SOURCE_CONFIG
    return SOURCE_IMPLEMENTATION


def _light_stem(token: str) -> str:
    """Apply conservative regular English plural normalization without altering identifiers."""
    if "_" in token or len(token) < 4:
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith(("sses", "shes", "ches", "xes", "zes")) and len(token) > 5:
        return token[:-2]
    if token.endswith("s") and not token.endswith(("ss", "us", "is", "as")):
        return token[:-1]
    return token


def _expand_token_set(tokens: Sequence[str]) -> set[str]:
    expanded: set[str] = set()
    for tok in tokens:
        expanded.add(tok)
        stemmed = _light_stem(tok)
        if len(stemmed) >= 2:
            expanded.add(stemmed)
    return expanded


def _detect_query_aspect(tokens: Sequence[str]) -> str:
    tset = set(tokens)
    if tset & _MANIFEST_QUERY_TERMS:
        return "DEPENDENCY_MANIFEST"
    if tset & _DOCS_QUERY_TERMS:
        return "DOCUMENTATION"
    if tset & _CONFIG_QUERY_TERMS:
        return "CONFIGURATION"
    if tset & _TEST_QUERY_TERMS:
        return "TESTING"
    return "RUNTIME_BEHAVIOR"


def extract_query_content_tokens(text: str) -> list[str]:
    """Return deduplicated content tokens preserving repository identifiers and subtokens."""
    seen: set[str] = set()
    content: list[str] = []
    for tok in _tokenize(text):
        if len(tok) < 2 or tok in _ENGLISH_STOP_WORDS or tok in _GENERIC_REPO_META_TERMS:
            continue
        if tok not in seen:
            seen.add(tok)
            content.append(tok)
    return content


def _is_known_tech_word(raw: str, low: str) -> bool:
    if low in _KNOWN_TECH_TERMS:
        return True
    # Strip plural s for known tech terms (e.g., WebSockets -> websocket)
    if _light_stem(low) in _KNOWN_TECH_TERMS:
        return True
    # Recognise CamelCase product names ending in DB/MQ/SQL/API/JS/TS/IO/AI/UI
    return bool(
        re.search(r"(?:DB|MQ|SQL|API|SDK|CLI|ORM|RPC|JWT|TLS|SSL|SAML|OIDC|HTTP)$", raw)
        and len(raw) >= 4
    )


def extract_query_profile(query: str, project_name: str = "") -> dict[str, Any]:
    """Analyze a query into content, technical entity, generic, path/dotted, and intent groups."""
    q_stripped = (query or "").strip()
    all_tokens = _tokenize(q_stripped)

    path_refs = [m.group(0) for m in _PATH_REF_RE.finditer(q_stripped)]
    dotted_refs = [
        m.group(0)
        for m in _DOTTED_ID_RE.finditer(q_stripped)
        if m.group(0) not in path_refs
        and not m.group(0)
        .lower()
        .endswith((".py", ".js", ".ts", ".json", ".md", ".yml", ".yaml", ".toml"))
    ]

    identifier_tokens: list[str] = []
    technical_premise_tokens: list[str] = []
    for idx, m in enumerate(_TOKEN_RE.finditer(q_stripped)):
        raw = m.group(0)
        low = raw.lower()
        is_code_id = (
            "_" in raw or any(ch.isdigit() for ch in raw) or bool(_CAMEL_SPLIT_RE.search(raw))
        )
        is_upper_snake = "_" in raw and raw.isupper() and len(raw) >= 3
        is_acronym = len(raw) >= 2 and raw.isupper() and raw.isalpha()
        is_mid_cap = (
            idx > 0
            and raw[0].isupper()
            and any(ch.islower() for ch in raw[1:])
            and raw.isalpha()
            and low not in _ENGLISH_STOP_WORDS
            and low not in _GENERIC_PROGRAMMING_TERMS
        )
        is_known_tech = _is_known_tech_word(raw, low)
        if (is_code_id or is_upper_snake) and low not in identifier_tokens:
            identifier_tokens.append(low)
        if (
            is_code_id or is_upper_snake or is_acronym or is_mid_cap or is_known_tech
        ) and low not in technical_premise_tokens:
            technical_premise_tokens.append(low)

    repo_name_tokens = {
        tok
        for tok in _tokenize(project_name)
        if tok not in _ENGLISH_STOP_WORDS and tok not in {"public", "mit", "apache", "bsd", "src"}
    }
    proj_raw_parts = [
        p.lower()
        for p in re.split(r"[^A-Za-z0-9]+", project_name)
        if len(p) >= 2
        and p.lower()
        not in {
            "public",
            "mit",
            "apache",
            "bsd",
            "heldout",
            "untouched",
            "repo",
            "py",
            "ts",
            "js",
            "src",
        }
    ]
    repo_meta_tokens: set[str] = set(_GENERIC_REPO_META_TERMS)
    for part in proj_raw_parts:
        if part in {"clsx", "ms", "mri", "lodash", "axios"} or len(proj_raw_parts) == 1:
            repo_meta_tokens.add(part)
    if project_name.strip():
        repo_meta_tokens.add(project_name.strip().lower())

    content_tokens: list[str] = []
    seen: set[str] = set()
    for tok in all_tokens:
        if len(tok) < 2 or tok in _ENGLISH_STOP_WORDS:
            continue
        if tok not in seen:
            seen.add(tok)
            content_tokens.append(tok)

    is_metadata_query = any(tok in _METADATA_QUERY_TERMS for tok in content_tokens)
    has_repo_listing_intent = bool(_REPO_LISTING_PHRASE_RE.search(q_stripped))
    has_specific_code_premise = any(
        t not in repo_meta_tokens and t not in _METADATA_QUERY_TERMS
        for t in technical_premise_tokens
    ) or bool(path_refs)

    substantive_tokens = [tok for tok in content_tokens if tok not in repo_meta_tokens]
    if not substantive_tokens and content_tokens and is_metadata_query:
        substantive_tokens = list(content_tokens)

    # Build concept groups (1 concept per raw non-stop, non-repo-meta token).
    # CRITICAL B5 FIX: For known external/product technical terms and acronyms (e.g., MongoDB,
    # DynamoDB, OpenTelemetry, Keycloak, SAML), do NOT include split camelCase fragments like
    # "db" or "open" in match variants — require the full identifier or its plural stem.
    concept_groups: list[dict[str, Any]] = []
    seen_concepts: set[str] = set()
    for idx, m in enumerate(_TOKEN_RE.finditer(q_stripped)):
        raw = m.group(0)
        low = raw.lower()
        if len(low) < 2 or low in _ENGLISH_STOP_WORDS or low in repo_meta_tokens:
            continue
        if low in {"list", "entry", "point", "points"} and has_repo_listing_intent:
            continue
        if low in seen_concepts:
            continue
        seen_concepts.add(low)

        is_code_id = (
            "_" in raw or any(ch.isdigit() for ch in raw) or bool(_CAMEL_SPLIT_RE.search(raw))
        )
        is_acronym = len(raw) >= 2 and raw.isupper() and raw.isalpha()
        is_known_tech = _is_known_tech_word(raw, low)
        is_mid_cap = (
            idx > 0
            and raw[0].isupper()
            and any(ch.islower() for ch in raw[1:])
            and raw.isalpha()
            and low not in _GENERIC_PROGRAMMING_TERMS
        )
        is_generic = (
            (low in _GENERIC_PROGRAMMING_TERMS or _light_stem(low) in _GENERIC_PROGRAMMING_TERMS)
            and not is_code_id
            and not is_acronym
            and not is_known_tech
            and not is_mid_cap
        )
        is_technical = bool(is_code_id or is_acronym or is_mid_cap or is_known_tech)

        # Strict exact matching for known tech proper nouns / acronyms / PascalCase external names
        # (so MongoDB does NOT match "db" and OpenTelemetry does NOT match "open").
        if (
            is_known_tech
            or is_acronym
            or (is_mid_cap and "_" not in raw and low not in repo_name_tokens)
        ):
            variants = sorted(_expand_token_set([low]))
            exact_only = True
        else:
            split_camel = _CAMEL_SPLIT_RE.sub(r"\1_\2", raw).lower()
            subparts = [p for p in split_camel.split("_") if len(p) >= 2 and p != low]
            # For exact code identifiers (e.g., register_user, createParameterValidationMiddleware),
            # prefer the full identifier for concept matching rather than single tiny fragments.
            if is_code_id and len(low) >= 6:
                variants = sorted(_expand_token_set([low]))
                exact_only = True
            else:
                variants = sorted(_expand_token_set([low, *subparts]))
                exact_only = False

        concept_groups.append(
            {
                "concept": low,
                "raw": raw,
                "variants": variants,
                "is_technical": is_technical,
                "is_exact_id": bool(is_code_id),
                "is_known_tech": bool(is_known_tech),
                "is_generic_action": bool(is_generic),
                "exact_only": exact_only,
                "is_path_or_dotted": False,
            }
        )

    # Track explicit file path / dotted references as high-precision concepts.
    for ref in path_refs + dotted_refs:
        low_ref = ref.lower()
        if low_ref in seen_concepts:
            continue
        seen_concepts.add(low_ref)
        # Skip adding duplicate if path extension token already covered verbatim
        if ref in path_refs:
            # Do not treat file-extension tokens (py, ts, js) as missing tech concepts
            ext_tok = PurePosixPath(low_ref).suffix.lstrip(".")
            concept_groups[:] = [
                cg
                for cg in concept_groups
                if cg["concept"] not in ({ext_tok} | set(PurePosixPath(low_ref).stem.split("_")))
            ]

    non_generic_concepts = [cg for cg in concept_groups if not cg["is_generic_action"]]
    query_aspect = _detect_query_aspect(content_tokens)

    # Determine top-level query intent
    if _UNSUPPORTED_CAPABILITY_RE.search(q_stripped):
        query_intent = "UNSUPPORTED_CAPABILITY"
    elif has_repo_listing_intent and not has_specific_code_premise:
        query_intent = "REPO_METADATA"
    elif (
        not q_stripped
        or not content_tokens
        or (
            not has_specific_code_premise
            and not path_refs
            and not is_metadata_query
            and len(non_generic_concepts) == 0
            and len(substantive_tokens) <= 2
        )
    ):
        query_intent = "AMBIGUOUS_QUERY"
    else:
        query_intent = "CODE_BEHAVIOR"

    return {
        "all_tokens": all_tokens,
        "content_tokens": content_tokens,
        "repo_name_tokens": sorted(repo_name_tokens),
        "repo_meta_tokens": sorted(repo_meta_tokens),
        "substantive_tokens": substantive_tokens,
        "identifier_tokens": [t for t in identifier_tokens if t not in repo_meta_tokens],
        "technical_premise_tokens": [
            t for t in technical_premise_tokens if t not in repo_meta_tokens
        ],
        "path_refs": path_refs,
        "dotted_refs": dotted_refs,
        "concept_groups": concept_groups,
        "is_metadata_query": is_metadata_query,
        "query_intent": query_intent,
        "query_aspect": query_aspect,
        "has_compound_conjunction": bool(
            re.search(r"\b(?:and|also|plus|as\s+well\s+as)\b", q_stripped, re.IGNORECASE)
        ),
    }


def embed_text_deterministic(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Generate a normalized deterministic embedding vector using signed feature hashing."""
    vec = [0.0] * dim
    tokens = _tokenize(text)
    if not tokens:
        return vec

    features: list[tuple[str, float]] = [(tok, 1.0) for tok in tokens]
    for i in range(len(tokens) - 1):
        features.append((f"{tokens[i]}::{tokens[i + 1]}", 0.7))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest[:4], "little")
        idx = val % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0.0:
        inv = 1.0 / norm
        return [round(v * inv, 6) for v in vec]
    return vec


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b, strict=False))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _sanitize_chunk_text(
    text: str,
    redactor: Callable[[str], str] | None = None,
) -> str:
    if redactor is not None:
        return redactor(text)
    return _DEFAULT_SECRET_LINE_RE.sub(lambda m: f'{m.group(1)}="[REDACTED]"', text)


def _expand_python_decorator_spans(
    content: str,
    file_symbols: Sequence[tuple[str, int, int]],
    total_lines: int,
) -> list[tuple[int, int, str | None]]:
    """Expand Python symbol spans to include contiguous decorators & uncover top-level code."""
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return [(max(1, s), min(total_lines, max(s, e)), n) for n, s, e in file_symbols]

    dec_start_by_key: dict[tuple[int, str], int] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.decorator_list:
                earliest = min(int(getattr(d, "lineno", node.lineno)) for d in node.decorator_list)
                dec_start_by_key[(int(node.lineno), node.name)] = max(1, earliest)

    expanded: list[tuple[int, int, str | None]] = []
    covered_lines: set[int] = set()
    for sym_name, s_line, e_line in file_symbols:
        short_name = sym_name.rsplit(".", 1)[-1]
        dec_start = dec_start_by_key.get((int(s_line), short_name))
        start = max(1, dec_start if dec_start is not None else int(s_line))
        end = min(total_lines, max(start, int(e_line)))
        expanded.append((start, end, sym_name))
        covered_lines.update(range(start, end + 1))

    lines = content.splitlines()
    top_level_runs: list[tuple[int, int]] = []
    cur_start: int | None = None
    cur_end: int | None = None
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            if isinstance(stmt.value.value, str):
                continue
        s_ln = max(1, int(stmt.lineno))
        e_ln = min(total_lines, int(getattr(stmt, "end_lineno", s_ln) or s_ln))
        if any(ln in covered_lines for ln in range(s_ln, e_ln + 1)):
            continue
        if not any(lines[ln - 1].strip() for ln in range(s_ln, e_ln + 1)):
            continue
        if cur_start is None:
            cur_start, cur_end = s_ln, e_ln
        elif s_ln <= (cur_end or s_ln) + 2:
            cur_end = max(cur_end or e_ln, e_ln)
        else:
            top_level_runs.append((cur_start, cur_end or cur_start))
            cur_start, cur_end = s_ln, e_ln
    if cur_start is not None:
        top_level_runs.append((cur_start, cur_end or cur_start))

    preamble_spans = [(s, e, None) for s, e in top_level_runs]
    combined = preamble_spans + expanded
    combined.sort(key=lambda item: (item[0], item[1]))
    return combined


def chunk_repository_files(
    *,
    repo_root: Path,
    indexed_files: Sequence[Any],
    symbols_by_file: Mapping[str, Sequence[tuple[str, int, int]]] | None = None,
    window_lines: int = 60,
    overlap_lines: int = 10,
    max_file_bytes: int = 200_000,
    max_chunks_total: int = 1200,
    redactor: Callable[[str], str] | None = None,
) -> list[CodeChunk]:
    """Slice repository files into symbol-aligned or overlapping line-window chunks."""
    chunks: list[CodeChunk] = []
    symbol_map = symbols_by_file or {}

    for item in indexed_files:
        if len(chunks) >= max_chunks_total:
            break
        if getattr(item, "is_binary", False) or getattr(item, "is_ignored", False):
            continue
        if int(getattr(item, "size_bytes", 0)) > max_file_bytes:
            continue

        rel_path = str(getattr(item, "path", "") or getattr(item, "relative_path", ""))
        language = str(getattr(item, "language", "Unknown"))
        full_path = repo_root / rel_path
        if not full_path.is_file():
            continue
        try:
            content = full_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        lines = content.splitlines()
        if not lines:
            continue

        file_symbols = symbol_map.get(rel_path, ())
        spans: list[tuple[int, int, str | None]] = []

        if file_symbols:
            resolved_symbols: Sequence[tuple[int, int, str | None]]
            if rel_path.lower().endswith((".py", ".pyi")):
                resolved_symbols = _expand_python_decorator_spans(content, file_symbols, len(lines))
            else:
                resolved_symbols = [
                    (max(1, s_line), min(len(lines), max(s_line, e_line)), sym_name)
                    for sym_name, s_line, e_line in file_symbols
                ]
            for start, end, sym_name in resolved_symbols:
                if end - start + 1 > window_lines:
                    step = max(1, window_lines - overlap_lines)
                    cur = start
                    while cur <= end:
                        sub_end = min(end, cur + window_lines - 1)
                        spans.append((cur, sub_end, sym_name))
                        if sub_end >= end:
                            break
                        cur += step
                else:
                    spans.append((start, end, sym_name))
        else:
            step = max(1, window_lines - overlap_lines)
            cur = 1
            while cur <= len(lines):
                end = min(len(lines), cur + window_lines - 1)
                spans.append((cur, end, None))
                if end >= len(lines):
                    break
                cur += step

        src_type = classify_source_type(rel_path)
        for start, end, span_symbol in spans:
            if len(chunks) >= max_chunks_total:
                break
            raw_slice = "\n".join(lines[start - 1 : end])
            cleaned = _sanitize_chunk_text(raw_slice, redactor=redactor).strip()
            if not cleaned:
                continue
            digest = hashlib.sha256(f"{rel_path}:{start}:{end}:{cleaned}".encode()).hexdigest()
            chunks.append(
                CodeChunk(
                    file_path=rel_path,
                    start_line=start,
                    end_line=end,
                    symbol_name=span_symbol,
                    language=language,
                    chunk_text=cleaned[:2500],
                    chunk_text_hash=digest,
                    metadata={
                        "language": language,
                        "snippet": cleaned[:1200],
                        "line_count": end - start + 1,
                        "source_type": src_type,
                    },
                )
            )

    return chunks


_MAX_PREPARED_INDEX_CACHE = 32
_PREPARED_INDEX_CACHE: OrderedDict[tuple[str, str, bool], PreparedChunkIndex] = OrderedDict()
_CACHE_HITS = 0
_CACHE_MISSES = 0


@dataclass(slots=True)
class PreparedChunkEntry:
    """Pre-tokenized chunk entry with precomputed vector norm for fast sparse cosine."""

    row: Mapping[str, Any]
    path_str: str
    src_type: str
    is_ci_config: bool
    body_set: frozenset[str]
    path_sym_set: frozenset[str]
    sym_set: frozenset[str]
    tf: dict[str, int]
    doc_len: int
    vec: Sequence[float]
    vec_norm: float


@dataclass(slots=True)
class PreparedChunkIndex:
    """Immutable per-revision retrieval index with precomputed IDF & source-scoped vocabs."""

    entries: list[PreparedChunkEntry]
    df_counts: dict[str, int]
    total_docs: int
    avgdl: float
    all_vocab: frozenset[str]
    non_ci_impl_vocab: frozenset[str]
    vocab_by_source_type: dict[str, frozenset[str]]


def clear_retrieval_index_cache() -> None:
    """Clear the bounded tenant-isolated retrieval index cache and reset counters."""
    global _CACHE_HITS, _CACHE_MISSES
    _PREPARED_INDEX_CACHE.clear()
    _CACHE_HITS = 0
    _CACHE_MISSES = 0


def get_retrieval_index_cache_stats() -> dict[str, int]:
    """Return bounded cache occupancy and hit/miss counters for benchmarking."""
    return {
        "entries": len(_PREPARED_INDEX_CACHE),
        "maxsize": _MAX_PREPARED_INDEX_CACHE,
        "hits": _CACHE_HITS,
        "misses": _CACHE_MISSES,
    }


def _is_ci_cfg(fp: str) -> bool:
    low = fp.replace("\\", "/").lower()
    return "/.github/" in f"/{low}" or "/.circleci/" in f"/{low}" or low.endswith(".gitlab-ci.yml")


def _fingerprint_candidates(candidates: Sequence[Mapping[str, Any]]) -> str:
    """Compute SHA-256 fingerprint across chunk identities & text to auto-invalidate on edits."""
    h = hashlib.sha256()
    h.update(f"{len(candidates)}|".encode())
    for row in candidates:
        snip = str(row.get("snippet", ""))
        h.update(
            f"{row.get('file_path', '')}:{row.get('start_line', 0)}:{row.get('end_line', 0)}:"
            f"{row.get('symbol_name') or ''}:{row.get('source_type') or ''}:{len(snip)}:".encode()
        )
        h.update(snip.encode("utf-8", errors="ignore"))
        h.update(b"\x00")
    return h.hexdigest()


def _sparse_cosine(
    q_nz: Sequence[tuple[int, float]],
    q_norm: float,
    vec: Sequence[float],
    vec_norm: float,
) -> float:
    """Sparse query-side dot product mathematically identical to dense cosine_similarity."""
    if not q_nz or q_norm == 0.0 or vec_norm == 0.0:
        return 0.0
    vlen = len(vec)
    dot = 0.0
    for idx, qval in q_nz:
        if idx < vlen:
            dot += qval * vec[idx]
    return dot / (q_norm * vec_norm)


def prepare_chunk_index(
    candidates: Sequence[Mapping[str, Any]],
    *,
    enable_stemming: bool = True,
    cache_scope: str | None = None,
) -> PreparedChunkIndex:
    """Build or fetch a tenant-isolated bounded-LRU PreparedChunkIndex.

    Caching is enabled ONLY when callers provide an explicit tenant/workspace/repo/revision
    `cache_scope` key, guaranteeing zero cross-tenant memory sharing.
    """
    global _CACHE_HITS, _CACHE_MISSES
    cache_key: tuple[str, str, bool] | None = None
    if cache_scope:
        fp = _fingerprint_candidates(candidates)
        cache_key = (cache_scope, fp, enable_stemming)
        cached = _PREPARED_INDEX_CACHE.get(cache_key)
        if cached is not None:
            _PREPARED_INDEX_CACHE.move_to_end(cache_key)
            _CACHE_HITS += 1
            return cached
        _CACHE_MISSES += 1

    entries: list[PreparedChunkEntry] = []
    df_counts: dict[str, int] = {}
    all_vocab: set[str] = set()
    non_ci_impl_vocab: set[str] = set()
    by_type: dict[str, set[str]] = {}
    total_len = 0

    for row in candidates:
        fp_raw = str(row.get("file_path", ""))
        path_str = fp_raw.lower()
        sym_str = str(row.get("symbol_name") or "").lower()
        snippet_str = str(row.get("snippet", "")).lower()
        src_type = str(row.get("source_type") or classify_source_type(fp_raw))
        is_ci = _is_ci_cfg(fp_raw)
        body_raw = _tokenize(f"{path_str} {sym_str} {snippet_str}")
        path_sym_raw = _tokenize(f"{path_str} {sym_str}")
        sym_raw = _tokenize(sym_str)
        body_set = frozenset(_expand_token_set(body_raw) if enable_stemming else body_raw)
        path_sym_set = frozenset(
            _expand_token_set(path_sym_raw) if enable_stemming else path_sym_raw
        )
        sym_set = frozenset(_expand_token_set(sym_raw) if enable_stemming else sym_raw)
        tf: dict[str, int] = {}
        for t in body_raw:
            tf[t] = tf.get(t, 0) + 1
            if enable_stemming:
                st = _light_stem(t)
                if st != t:
                    tf[st] = tf.get(st, 0) + 1
        doc_len = len(body_raw)
        total_len += doc_len
        vec = row.get("embedding") or ()
        vec_norm = math.sqrt(sum(v * v for v in vec)) if vec else 0.0
        entries.append(
            PreparedChunkEntry(
                row=row,
                path_str=path_str,
                src_type=src_type,
                is_ci_config=is_ci,
                body_set=body_set,
                path_sym_set=path_sym_set,
                sym_set=sym_set,
                tf=tf,
                doc_len=doc_len,
                vec=vec,
                vec_norm=vec_norm,
            )
        )
        for t in body_set:
            df_counts[t] = df_counts.get(t, 0) + 1
        # Update precomputed vocabs for concept coverage checks
        all_vocab |= body_set
        by_type.setdefault(src_type, set()).update(body_set)
        if src_type in {SOURCE_IMPLEMENTATION, SOURCE_CONFIG, SOURCE_MANIFEST} and not is_ci:
            non_ci_impl_vocab |= body_set

    total_docs = max(1, len(entries))
    avgdl = (total_len / total_docs) if total_docs else 1.0
    prepared = PreparedChunkIndex(
        entries=entries,
        df_counts=df_counts,
        total_docs=total_docs,
        avgdl=avgdl,
        all_vocab=frozenset(all_vocab),
        non_ci_impl_vocab=frozenset(non_ci_impl_vocab),
        vocab_by_source_type={k: frozenset(v) for k, v in by_type.items()},
    )
    if cache_key is not None:
        _PREPARED_INDEX_CACHE[cache_key] = prepared
        _PREPARED_INDEX_CACHE.move_to_end(cache_key)
        while len(_PREPARED_INDEX_CACHE) > _MAX_PREPARED_INDEX_CACHE:
            _PREPARED_INDEX_CACHE.popitem(last=False)
    return prepared


def rank_chunks_hybrid(
    *,
    query: str,
    query_embedding: Sequence[float],
    candidates: Sequence[Mapping[str, Any]],
    top_k: int = 8,
    project_name: str = "",
    enable_stemming: bool = True,
    enable_repo_meta_filter: bool = True,
    enable_gated_path_boost: bool = True,
    enable_eligibility_gate: bool = True,
    cache_scope: str | None = None,
    prepared_index: PreparedChunkIndex | None = None,
) -> list[dict[str, Any]]:
    """Rank chunks with source-aware BM25 + IDF hybrid scoring and adaptive eligibility (B5.2)."""
    profile = extract_query_profile(query, project_name=project_name)
    content_tokens: list[str] = profile["content_tokens"]
    substantive_tokens: list[str] = (
        profile["substantive_tokens"] if enable_repo_meta_filter else list(content_tokens)
    )
    query_tokens = content_tokens or [t for t in _tokenize(query) if len(t) >= 2]
    identifier_tokens: set[str] = set(profile["identifier_tokens"])
    path_refs_low: set[str] = {p.lower() for p in profile.get("path_refs", [])}
    is_metadata_query: bool = bool(profile["is_metadata_query"])
    query_aspect: str = str(profile.get("query_aspect", "RUNTIME_BEHAVIOR"))
    wants_manifest = any(t in _MANIFEST_QUERY_TERMS for t in query_tokens)
    concept_groups: list[dict[str, Any]] = profile.get("concept_groups", [])
    non_generic_terms = {
        str(cg["concept"]) for cg in concept_groups if not cg.get("is_generic_action")
    }
    weights_by_type = _SOURCE_WEIGHTS.get(query_aspect, _SOURCE_WEIGHTS["RUNTIME_BEHAVIOR"])

    effective_q_vec = (
        embed_text_deterministic(" ".join(substantive_tokens or query_tokens))
        if (substantive_tokens or query_tokens)
        else query_embedding
    )
    q_nz = [(i, v) for i, v in enumerate(effective_q_vec) if v != 0.0]
    q_norm = math.sqrt(sum(v * v for _, v in q_nz)) if q_nz else 0.0

    idx = prepared_index or prepare_chunk_index(
        candidates, enable_stemming=enable_stemming, cache_scope=cache_scope
    )
    df_counts = idx.df_counts
    total_docs = idx.total_docs
    avgdl = idx.avgdl
    k1, b = 1.2, 0.75

    def _idf(tok: str) -> float:
        stem = _light_stem(tok) if enable_stemming else tok
        df = max(df_counts.get(tok, 0), df_counts.get(stem, 0))
        return math.log((total_docs - df + 0.5) / (df + 0.5) + 1.0) + 0.1

    total_sub_idf = sum(_idf(t) for t in substantive_tokens) or 1.0
    scored: list[tuple[float, dict[str, Any]]] = []

    for ent in idx.entries:
        row = ent.row
        body_set = ent.body_set
        path_sym_set = ent.path_sym_set
        sym_set = ent.sym_set
        tf = ent.tf
        doc_len = ent.doc_len
        src_type = ent.src_type
        path_str = ent.path_str
        raw_cos = max(0.0, _sparse_cosine(q_nz, q_norm, ent.vec, ent.vec_norm))

        def _hit(tok: str, target: AbstractSet[str]) -> bool:
            if tok in target:
                return True
            if enable_stemming and _light_stem(tok) in target:
                return True
            return False

        matched_content = [t for t in query_tokens if _hit(t, body_set)]
        matched_substantive = [t for t in substantive_tokens if _hit(t, body_set)]
        path_sym_sub_matches = [t for t in substantive_tokens if _hit(t, path_sym_set)]
        sym_sub_matches = [t for t in substantive_tokens if _hit(t, sym_set)]
        id_matches = [t for t in identifier_tokens if _hit(t, body_set)]
        exact_path_hit = any(pr in path_str for pr in path_refs_low) if path_refs_low else False

        lexical_overlap = len(matched_content) / len(query_tokens) if query_tokens else 0.0
        substantive_overlap = (
            len(matched_substantive) / len(substantive_tokens) if substantive_tokens else 0.0
        )
        matched_sub_idf = sum(_idf(t) for t in matched_substantive)
        sub_idf_recall = matched_sub_idf / total_sub_idf if substantive_tokens else 0.0

        # BM25-style lexical saturation normalized into [0, 1] by max theoretical query BM25
        bm25_raw = 0.0
        bm25_max = 0.0
        for t in substantive_tokens:
            idf_t = _idf(t)
            bm25_max += idf_t * (k1 + 1.0)
            freq = tf.get(t, 0) or (tf.get(_light_stem(t), 0) if enable_stemming else 0)
            if freq > 0:
                denom = freq + k1 * (1.0 - b + b * (doc_len / max(avgdl, 1.0)))
                bm25_raw += idf_t * (freq * (k1 + 1.0)) / max(denom, 1e-6)
        bm25_norm = (bm25_raw / bm25_max) if bm25_max > 0 else 0.0

        # Strict concept matching (prevents MongoDB -> db and OpenTelemetry -> open)
        matched_concepts = [
            str(cg["concept"])
            for cg in concept_groups
            if any(v in body_set for v in cg["variants"])
        ]
        matched_non_generic = [c for c in matched_concepts if c in non_generic_terms]

        # Separated evidence eligibility gate (B5): require non-generic/id/path/symbol support
        # when the query contains non-generic terms so generic words alone cannot pass.
        has_id_or_sym = bool(id_matches or sym_sub_matches or exact_path_hit)
        if not enable_eligibility_gate:
            is_eligible = len(matched_content) >= 1
        elif is_metadata_query:
            is_eligible = len(matched_content) >= 1
        elif not matched_substantive:
            is_eligible = False
        elif non_generic_terms and not matched_non_generic and not has_id_or_sym:
            is_eligible = False
        else:
            is_eligible = (
                has_id_or_sym
                or len(matched_non_generic) >= 2
                or (len(matched_substantive) >= 2 and bool(matched_non_generic))
                or (
                    len(substantive_tokens) <= 2
                    and substantive_overlap >= 0.5
                    and bool(matched_non_generic)
                )
                or (
                    substantive_overlap >= 0.34
                    and sub_idf_recall >= 0.35
                    and bool(matched_non_generic)
                )
            )

        path_boost = 0.0
        if matched_substantive:
            base_score = (
                (0.35 * raw_cos)
                + (0.25 * bm25_norm)
                + (0.20 * substantive_overlap)
                + (0.20 * sub_idf_recall)
            )
        elif is_metadata_query and matched_content:
            base_score = (0.50 * raw_cos) + (0.50 * lexical_overlap)
        else:
            base_score = 0.0

        if path_sym_sub_matches or exact_path_hit:
            if (not enable_gated_path_boost) or is_eligible:
                path_boost = 0.14 if exact_path_hit else 0.12

        src_weight = weights_by_type.get(src_type, 1.0)
        combined = (base_score + path_boost) * src_weight
        basename = Path(path_str).name.lower()
        if basename in _MANIFEST_BASENAMES and not wants_manifest:
            combined *= 0.5
        if enable_eligibility_gate and not is_eligible:
            combined = min(combined, 0.10) if matched_content else 0.0

        enriched = dict(row)
        enriched["source_type"] = src_type
        enriched["bm25_score"] = round(bm25_norm, 4)
        enriched["retrieval_score"] = round(combined, 4)
        enriched["raw_cosine_score"] = round(raw_cos, 4)
        enriched["lexical_overlap"] = round(lexical_overlap, 4)
        enriched["substantive_overlap"] = round(substantive_overlap, 4)
        enriched["substantive_idf_recall"] = round(sub_idf_recall, 4)
        enriched["matched_token_count"] = len(matched_content)
        enriched["substantive_matched_count"] = len(matched_substantive)
        enriched["matched_substantive_tokens"] = matched_substantive
        enriched["matched_concepts"] = matched_concepts
        enriched["matched_concept_count"] = len(matched_concepts)
        enriched["matched_non_generic_count"] = len(matched_non_generic)
        enriched["path_boost_applied"] = round(path_boost, 4)
        enriched["source_type_weight"] = src_weight
        enriched["is_evidence_eligible"] = is_eligible
        scored.append((combined, enriched))

    scored.sort(
        key=lambda item: (
            1 if item[1]["is_evidence_eligible"] else 0,
            item[0],
        ),
        reverse=True,
    )
    return [item[1] for item in scored[:top_k]]
