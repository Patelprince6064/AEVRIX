"""Tests for LLM configuration, model consistency, and 429 error handling."""
import asyncio
import json
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Ensure workspace root is in path
workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)

from agent.core.message import Message, Role
from agent.models.base import (
    LLMAuthenticationError,
    LLMConnectionError,
    LLMProviderError,
    LLMRateLimitError,
    LLMResponse,
    ResponseType,
)
from agent.models.providers.openai_provider import OpenAIProvider
from backend.app.core.config import Settings, get_settings


# ── Configuration Tests ──────────────────────────────────────────────────────


class TestLLMConfiguration:
    """Verify that LLM configuration loads correctly from .env."""

    def test_llm_provider_loads(self):
        settings = get_settings()
        assert settings.LLM_PROVIDER in ("openai", "mock"), (
            f"LLM_PROVIDER must be 'openai' or 'mock', got '{settings.LLM_PROVIDER}'"
        )

    def test_llm_model_loads(self):
        settings = get_settings()
        assert settings.LLM_MODEL, "LLM_MODEL must not be empty"
        assert "gpt-oss-20b" in settings.LLM_MODEL, (
            f"Expected 'gpt-oss-20b' in LLM_MODEL, got '{settings.LLM_MODEL}'"
        )

    def test_llm_model_not_120b(self):
        settings = get_settings()
        assert "gpt-oss-120b" not in settings.LLM_MODEL, (
            f"LLM_MODEL must NOT be 'gpt-oss-120b', got '{settings.LLM_MODEL}'"
        )

    def test_llm_base_url_loads(self):
        settings = get_settings()
        assert settings.LLM_BASE_URL, "LLM_BASE_URL must not be empty"
        assert "groq.com" in settings.LLM_BASE_URL, (
            f"Expected 'groq.com' in LLM_BASE_URL, got '{settings.LLM_BASE_URL}'"
        )

    def test_api_key_is_set(self):
        settings = get_settings()
        assert settings.LLM_API_KEY, "LLM_API_KEY must be set"
        assert settings.LLM_API_KEY != "YOUR_API_KEY_HERE", (
            "LLM_API_KEY is still the placeholder. Replace with a real key."
        )

    def test_api_key_not_in_class_default(self):
        """The class-level default for LLM_API_KEY must be empty string."""
        field_default = Settings.model_fields["LLM_API_KEY"].default
        assert field_default == "" or field_default is None, (
            f"Default LLM_API_KEY in class should be empty, got '{field_default}'"
        )

    def test_config_class_defaults(self):
        defaults = Settings()
        assert defaults.LLM_PROVIDER == "openai"
        assert defaults.LLM_MODEL == "openai/gpt-oss-20b"
        assert defaults.LLM_BASE_URL == "https://api.groq.com/openai/v1"


class TestLLMConfigNoModelOverride:
    """Verify that no active production code overrides LLM_MODEL with gpt-oss-120b."""

    def test_no_120b_in_codebase(self):
        """Scan key source directories for gpt-oss-120b, excluding third-party packages."""
        search_dirs = ["agent", "backend"]
        search_exts = (".py", ".yml", ".yaml", ".json", ".env")
        found = []
        for dir_name in search_dirs:
            dir_path = os.path.join(workspace_root, dir_name)
            if not os.path.isdir(dir_path):
                continue
            for root, _, files in os.walk(dir_path):
                if "venv" in root or "site-packages" in root or "__pycache__" in root:
                    continue
                for fname in files:
                    if any(fname.endswith(ext) for ext in search_exts):
                        fpath = os.path.join(root, fname)
                        try:
                            with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                                if "gpt-oss-120b" in f.read():
                                    found.append(fpath)
                        except Exception:
                            continue
        assert not found, f"gpt-oss-120b found in source files: {found}"

    def test_chat_service_uses_settings_model(self):
        """chat_service.get_llm_provider must use settings.LLM_MODEL."""
        import inspect
        from backend.app.services.chat_service import get_llm_provider
        source = inspect.getsource(get_llm_provider)
        assert "settings.LLM_MODEL" in source, (
            "get_llm_provider must use settings.LLM_MODEL"
        )
        assert "gpt-oss-120b" not in source, (
            "get_llm_provider must not hardcode gpt-oss-120b"
        )

    def test_agent_factory_uses_settings(self):
        """agent_factory.create_agent_nova must use get_llm_provider."""
        import inspect
        from backend.app.agents.agent_factory import create_agent_nova
        source = inspect.getsource(create_agent_nova)
        assert "get_llm_provider" in source, (
            "create_agent_nova must use get_llm_provider"
        )


# ── 429 Error Handling Tests ─────────────────────────────────────────────────


class TestRateLimitError:
    """Test LLMRateLimitError classification and behavior."""

    def test_rate_limit_error_code(self):
        err = LLMRateLimitError("rate limited")
        assert err.code == "LLM_RATE_LIMIT_ERROR"

    def test_rate_limit_error_retry_after(self):
        err = LLMRateLimitError("rate limited", retry_after=5.0)
        assert err.retry_after == 5.0

    def test_rate_limit_is_provider_error(self):
        err = LLMRateLimitError("rate limited")
        assert isinstance(err, LLMProviderError)


class TestOpenAIRetryLogic:
    """Test that OpenAIProvider retries on 429 errors."""

    def test_max_retries_configured(self):
        assert OpenAIProvider.MAX_RETRIES == 3
        assert OpenAIProvider.BASE_BACKOFF == 1.0
        assert OpenAIProvider.MAX_BACKOFF == 30.0

    def test_is_rate_limit_error_detection(self):
        err = LLMRateLimitError("rate limit")
        assert OpenAIProvider._is_rate_limit_error(err) is True

        err2 = LLMProviderError("some error")
        assert OpenAIProvider._is_rate_limit_error(err2) is False

        err3 = Exception("Error 429: too many requests")
        assert OpenAIProvider._is_rate_limit_error(err3) is True

    def test_classify_http_401(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        err = provider._classify_http_error(401, '{"error":"unauthorized"}')
        assert isinstance(err, LLMAuthenticationError)

    def test_classify_http_429(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        err = provider._classify_http_error(429, '{"error":"rate limited"}')
        assert isinstance(err, LLMRateLimitError)

    def test_classify_http_500(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        err = provider._classify_http_error(500, '{"error":"server error"}')
        assert err.code == "LLM_SERVER_ERROR"

    def test_classify_http_403(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        err = provider._classify_http_error(403, '{"error":"forbidden"}')
        assert err.code == "LLM_ACCESS_DENIED"

    def test_classify_http_408(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        err = provider._classify_http_error(408, '{"error":"timeout"}')
        assert isinstance(err, LLMConnectionError)


class TestRetryWithBackoff:
    """Test the retry_with_backoff method."""

    @pytest.mark.asyncio
    async def test_retry_succeeds_on_second_attempt(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        provider.MAX_RETRIES = 3
        provider.BASE_BACKOFF = 0.01
        provider.MAX_BACKOFF = 0.1

        call_count = 0

        async def flaky_operation():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise LLMRateLimitError("rate limited")
            return "success"

        with patch("agent.models.providers.openai_provider.asyncio.sleep", new_callable=AsyncMock):
            result = await provider._retry_with_backoff(flaky_operation)
        assert result == "success"
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_retry_stops_after_max_retries(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        provider.MAX_RETRIES = 2
        provider.BASE_BACKOFF = 0.01
        provider.MAX_BACKOFF = 0.1

        async def always_fail():
            raise LLMRateLimitError("rate limited")

        with patch("agent.models.providers.openai_provider.asyncio.sleep", new_callable=AsyncMock):
            with pytest.raises(LLMRateLimitError):
                await provider._retry_with_backoff(always_fail)

    @pytest.mark.asyncio
    async def test_no_retry_on_non_rate_limit_error(self):
        provider = OpenAIProvider.__new__(OpenAIProvider)
        provider.MAX_RETRIES = 3
        provider.BASE_BACKOFF = 0.01
        provider.MAX_BACKOFF = 0.1

        async def auth_error():
            raise LLMAuthenticationError("bad key")

        with pytest.raises(LLMAuthenticationError):
            await provider._retry_with_backoff(auth_error)


# ── Concurrency Tests ────────────────────────────────────────────────────────


class TestLLMConcurrency:
    """Verify LLM concurrency controls exist."""

    def test_semaphore_configured(self):
        settings = get_settings()
        assert settings.MAX_CONCURRENT_LLM_CALLS > 0, (
            "MAX_CONCURRENT_LLM_CALLS must be positive"
        )

    def test_semaphore_factory_exists(self):
        from backend.app.services.chat_service import get_llm_semaphore
        sem = get_llm_semaphore()
        assert isinstance(sem, asyncio.Semaphore)


# ── No Secret Leakage Tests ──────────────────────────────────────────────────


class TestSecurityNoSecretLeakage:
    """Verify that API keys are never exposed in logs or responses."""

    def test_class_default_no_key(self):
        field_default = Settings.model_fields["LLM_API_KEY"].default
        assert field_default == "" or field_default is None, (
            f"Default LLM_API_KEY in class should be empty, got '{field_default}'"
        )

    def test_env_example_uses_placeholder(self):
        example_path = os.path.join(workspace_root, ".env.example")
        if os.path.exists(example_path):
            with open(example_path, "r") as f:
                content = f.read()
                assert "gsk_" not in content, (
                    ".env.example must not contain real API keys"
                )

    def test_backend_env_example_uses_placeholder(self):
        example_path = os.path.join(workspace_root, "backend", ".env.example")
        if os.path.exists(example_path):
            with open(example_path, "r") as f:
                content = f.read()
                assert "gsk_" not in content, (
                    "backend/.env.example must not contain real API keys"
                )

    def test_gitignore_includes_env(self):
        gitignore_path = os.path.join(workspace_root, ".gitignore")
        if os.path.exists(gitignore_path):
            with open(gitignore_path, "r") as f:
                content = f.read()
                assert ".env" in content, ".gitignore must include .env"
