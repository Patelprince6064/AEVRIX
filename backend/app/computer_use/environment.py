"""Isolated environment management for computer-use sessions."""
import asyncio
import os
import shutil
import tempfile
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from backend.app.core.logging import logger


class IsolatedEnvironment:
    """Represents an isolated environment for computer-use operations."""

    def __init__(self, env_id: str, user_id: str):
        self.env_id = env_id
        self.user_id = user_id
        self.workspace_path = ""
        self.browser_profile_path = ""
        self.status = "created"
        self.network_config: Dict[str, Any] = {
            "allowed_domains": [],
            "blocked_domains": [],
            "request_limit": 100,
            "download_limit": 50,
            "upload_limit": 20,
        }
        self.resource_limits: Dict[str, Any] = {
            "max_cpu_seconds": 300,
            "max_memory_mb": 512,
            "max_storage_mb": 256,
        }
        self.created_at = datetime.now(tz=timezone.utc)
        self.destroyed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "env_id": self.env_id,
            "user_id": self.user_id,
            "workspace_path": self.workspace_path,
            "browser_profile_path": self.browser_profile_path,
            "status": self.status,
            "network_config": self.network_config,
            "resource_limits": self.resource_limits,
            "created_at": self.created_at.isoformat(),
            "destroyed_at": self.destroyed_at.isoformat() if self.destroyed_at else None,
        }


class EnvironmentManager:
    """Creates and manages isolated environments for computer-use sessions."""

    def __init__(self, base_path: str = "data/computer_use"):
        self.base_path = base_path
        self._environments: Dict[str, IsolatedEnvironment] = {}
        os.makedirs(base_path, exist_ok=True)

    def create_environment(self, env_id: str, user_id: str,
                           network_config: Optional[Dict] = None,
                           resource_limits: Optional[Dict] = None) -> IsolatedEnvironment:
        env = IsolatedEnvironment(env_id=env_id, user_id=user_id)
        workspace = os.path.join(self.base_path, env_id, "workspace")
        profile = os.path.join(self.base_path, env_id, "browser_profile")
        os.makedirs(workspace, exist_ok=True)
        os.makedirs(profile, exist_ok=True)
        env.workspace_path = workspace
        env.browser_profile_path = profile
        if network_config:
            env.network_config.update(network_config)
        if resource_limits:
            env.resource_limits.update(resource_limits)
        env.status = "ready"
        self._environments[env_id] = env
        logger.info(f"Created isolated environment: {env_id}")
        return env

    def get_environment(self, env_id: str) -> Optional[IsolatedEnvironment]:
        return self._environments.get(env_id)

    def start_environment(self, env_id: str) -> bool:
        env = self._environments.get(env_id)
        if not env:
            return False
        env.status = "running"
        logger.info(f"Started environment: {env_id}")
        return True

    def stop_environment(self, env_id: str) -> bool:
        env = self._environments.get(env_id)
        if not env:
            return False
        env.status = "stopped"
        logger.info(f"Stopped environment: {env_id}")
        return True

    def reset_environment(self, env_id: str) -> bool:
        env = self._environments.get(env_id)
        if not env:
            return False
        if env.workspace_path and os.path.exists(env.workspace_path):
            for item in os.listdir(env.workspace_path):
                path = os.path.join(env.workspace_path, item)
                if os.path.isfile(path):
                    os.remove(path)
                elif os.path.isdir(path):
                    shutil.rmtree(path)
        env.status = "ready"
        logger.info(f"Reset environment: {env_id}")
        return True

    def destroy_environment(self, env_id: str) -> bool:
        env = self._environments.pop(env_id, None)
        if not env:
            return False
        env_dir = os.path.join(self.base_path, env_id)
        if os.path.exists(env_dir):
            shutil.rmtree(env_dir, ignore_errors=True)
        env.status = "destroyed"
        env.destroyed_at = datetime.now(tz=timezone.utc)
        logger.info(f"Destroyed environment: {env_id}")
        return True

    def get_environment_status(self, env_id: str) -> Optional[str]:
        env = self._environments.get(env_id)
        return env.status if env else None

    def list_environments(self) -> list:
        return [e.to_dict() for e in self._environments.values()]
