"""Tests for deployment configuration, environment validation, and backup tools."""
import os
import tempfile
from pathlib import Path
import pytest

from backend.app.core.config import Settings
from backend.app.core.validate_env import validate_environment, INSECURE_SECRETS
from scripts.backup import create_backup_bundle, get_sha256
from scripts.restore import verify_checksum


def test_validate_environment_dev_mode():
    """Development environment validation succeeds with defaults."""
    report = validate_environment(strict_production=False)
    assert report.is_valid is True
    assert len(report.errors) == 0


def test_validate_environment_insecure_secrets_rejected_in_prod():
    """Insecure placeholder secrets are rejected in production."""
    fake_settings = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET="CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING",
        SECRET_KEY="CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING",
        DATABASE_URL="postgresql+asyncpg://postgres:pass@localhost:5432/testdb",
    )

    report = validate_environment(settings=fake_settings, strict_production=True)
    assert report.is_valid is False
    assert any("JWT_SECRET" in err for err in report.errors)
    assert any("SECRET_KEY" in err for err in report.errors)


def test_validate_environment_valid_prod_settings():
    """Valid random 64-character secrets succeed in production."""
    fake_settings = Settings(
        _env_file=None,
        APP_ENV="production",
        JWT_SECRET="a" * 64,
        SECRET_KEY="b" * 64,
        DATABASE_URL="postgresql+asyncpg://postgres:pass@localhost:5432/testdb",
        CORS_ORIGINS=["https://app.aevrix.ai"],
    )

    report = validate_environment(settings=fake_settings, strict_production=True)
    assert report.is_valid is True
    assert len(report.errors) == 0


def test_docker_compose_files_exist():
    """Verify production Docker compose files exist and have required services."""
    root = Path(__file__).resolve().parent.parent.parent
    compose_file = root / "docker-compose.yml"
    coolify_compose = root / "docker-compose.coolify.yml"

    assert compose_file.exists()
    assert coolify_compose.exists()

    content = compose_file.read_text()
    assert "postgres:" in content
    assert "backend:" in content
    assert "frontend:" in content
    assert "aevrix_internal" in content
    assert "aevrix_data:" in content
    assert "postgres_data:" in content


def test_backup_and_checksum_lifecycle(tmp_path):
    """Verify backup bundling and SHA-256 verification."""
    bundle = create_backup_bundle(output_dir=tmp_path, max_retention=3)
    assert bundle.exists()
    assert bundle.name.startswith("aevrix_backup_")

    chk_file = tmp_path / f"{bundle.name}.sha256"
    assert chk_file.exists()

    # Verify checksum
    assert verify_checksum(bundle) is True
