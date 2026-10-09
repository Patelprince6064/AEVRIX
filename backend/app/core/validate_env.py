"""Environment and deployment configuration validator for AEVRIX.

Validates required settings, secret strength, database connectivity,
CORS security, storage directories, and production-readiness without
leaking secret values in error messages or logs.
"""
import os
import sys
import asyncio
from dataclasses import dataclass, field
from typing import List, Tuple

# Ensure workspace root is in sys.path
workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)

from backend.app.core.config import get_settings


INSECURE_SECRETS = {
    "CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING",
    "your_secret_here",
    "secret",
    "password",
    "admin",
    "default_jwt_secret",
    "123456",
}


@dataclass
class ValidationReport:
    """Report detailing validation findings."""
    is_valid: bool = True
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: List[str] = field(default_factory=list)


def validate_environment(settings=None, strict_production: bool = False) -> ValidationReport:
    """Validate current application environment configuration."""
    if settings is None:
        settings = get_settings()
    report = ValidationReport()
    is_prod = settings.APP_ENV.lower() in ("production", "prod") or strict_production

    report.info.append(f"Validating configuration for environment: {settings.APP_ENV}")

    # 1. JWT_SECRET and SECRET_KEY
    for key_name, val in [("JWT_SECRET", settings.JWT_SECRET), ("SECRET_KEY", settings.SECRET_KEY)]:
        if not val or not val.strip():
            msg = f"{key_name} is empty. Critical security vulnerability."
            if is_prod:
                report.errors.append(msg)
                report.is_valid = False
            else:
                report.warnings.append(msg)
        elif val in INSECURE_SECRETS:
            msg = f"{key_name} contains an insecure default placeholder value. Must be replaced with a secure random key."
            if is_prod:
                report.errors.append(msg)
                report.is_valid = False
            else:
                report.warnings.append(msg)
        elif len(val) < 32 and is_prod:
            report.warnings.append(f"{key_name} is shorter than 32 characters. Recommended minimum is 64 characters for HMAC-SHA256.")

    # 2. Database URL
    db_url = settings.DATABASE_URL
    if not db_url:
        report.errors.append("DATABASE_URL is missing or empty.")
        report.is_valid = False
    elif is_prod and db_url.startswith("sqlite"):
        report.warnings.append(
            "DATABASE_URL is configured for SQLite in production. PostgreSQL (e.g. postgresql+asyncpg://...) is recommended for concurrent workloads and Coolify deployments."
        )

    # 3. LLM API Configuration
    if not settings.LLM_API_KEY:
        if settings.LLM_PROVIDER != "mock":
            report.warnings.append(
                f"LLM_API_KEY is not set while LLM_PROVIDER='{settings.LLM_PROVIDER}'. Real model reasoning will fall back to mock responses."
            )
    else:
        report.info.append(f"LLM Provider: {settings.LLM_PROVIDER} with model '{settings.LLM_MODEL}'")

    # 4. CORS Origins
    cors = settings.CORS_ORIGINS
    if isinstance(cors, list):
        if "*" in cors and is_prod:
            report.warnings.append("CORS_ORIGINS contains wildcard '*' in production with credentials enabled. Restrict to specific frontend domains.")
        else:
            report.info.append(f"CORS allowed origins count: {len(cors)}")

    # 5. Persistent Storage Directories
    data_dir = os.path.join(workspace_root, "data")
    logs_dir = os.path.join(workspace_root, "logs")
    for d in [data_dir, logs_dir]:
        if not os.path.exists(d):
            try:
                os.makedirs(d, exist_ok=True)
                report.info.append(f"Created persistent directory: {d}")
            except Exception as e:
                report.warnings.append(f"Could not create storage directory {d}: {e}")

    # 6. Web Research & Browser Settings
    if getattr(settings, "CRAWL4AI_ENABLED", False):
        report.info.append(f"Crawl4AI research enabled (max_pages={getattr(settings, 'CRAWL_MAX_PAGES', 5)})")
    if getattr(settings, "BROWSER_USE_ENABLED", False):
        report.info.append(f"Browser Use automation enabled (headless={getattr(settings, 'BROWSER_USE_HEADLESS', True)})")

    return report


async def check_database_connectivity() -> Tuple[bool, str]:
    """Test actual database connection asynchronously."""
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine
    settings = get_settings()

    engine_kwargs = {"echo": False}
    if settings.DATABASE_URL.startswith("sqlite"):
        engine_kwargs["connect_args"] = {"check_same_thread": False}

    test_engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)
    try:
        async with test_engine.connect() as conn:
            await asyncio.wait_for(conn.execute(text("SELECT 1")), timeout=5.0)
        await test_engine.dispose()
        return True, "Database connection successful."
    except Exception as e:
        await test_engine.dispose()
        return False, f"Database connection failed: {e}"


def run_cli_validation() -> int:
    """CLI entrypoint for environment validation."""
    print("=" * 60, flush=True)
    print("  AEVRIX Production Configuration Pre-Flight Validator", flush=True)
    print("=" * 60, flush=True)

    report = validate_environment()

    for item in report.info:
        print(f" [INFO]    {item}", flush=True)

    for warn in report.warnings:
        print(f" [WARNING] {warn}", flush=True)

    for err in report.errors:
        print(f" [ERROR]   {err}", flush=True)

    # Asynchronous DB check
    print("\nChecking database connectivity...", flush=True)
    try:
        db_ok, db_msg = asyncio.run(check_database_connectivity())
        if db_ok:
            print(f" [OK]      {db_msg}", flush=True)
        else:
            print(f" [WARNING] {db_msg}", flush=True)
    except Exception as e:
        print(f" [WARNING] Database test failed: {e}", flush=True)

    print("=" * 60, flush=True)
    if not report.is_valid:
        print(" FAILED: Critical configuration errors detected. Address errors above before deploying.", flush=True)
        return 1
    else:
        print(" PASSED: Environment configuration is valid.", flush=True)
        return 0


if __name__ == "__main__":
    sys.exit(run_cli_validation())
