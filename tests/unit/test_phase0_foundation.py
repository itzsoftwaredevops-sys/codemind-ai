"""Phase 0 foundation tests for repository structure, configuration, and hygiene."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "api" / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from codemind_api.config import PlatformSettings  # noqa: E402
from verify_env import parse_env_example, verify_repository  # noqa: E402


class TestPhase0Foundation(unittest.TestCase):
    """Verify Phase 0 monorepo structure, config contract, and Docker foundation."""

    def test_repository_structure_and_manifests(self) -> None:
        errors = verify_repository()
        self.assertEqual(errors, [], f"Foundation errors detected: {errors}")

    def test_platform_settings_from_env_example(self) -> None:
        env_values = parse_env_example(ROOT / ".env.example")
        settings = PlatformSettings.from_env(env_values)

        self.assertEqual(settings.app_env, "development")
        self.assertEqual(settings.app_name, "codemind-ai")
        self.assertEqual(settings.api_port, 8000)
        self.assertEqual(settings.max_upload_size_mb, 100)
        self.assertFalse(settings.ai_allow_external_egress_default)
        self.assertIn("postgresql+psycopg://", settings.database_url)

    def test_platform_settings_privacy_default_is_opt_in(self) -> None:
        settings = PlatformSettings.from_env({})
        self.assertFalse(settings.ai_allow_external_egress_default)

    def test_docker_compose_defines_core_services(self) -> None:
        compose_text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        for service in ("postgres:", "redis:", "api:", "worker:", "web:"):
            self.assertIn(service, compose_text)
        self.assertIn("pgvector/pgvector:pg16", compose_text)
        self.assertIn("redis:7-alpine", compose_text)


if __name__ == "__main__":
    unittest.main()
