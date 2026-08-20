"""Sandbox Manager coordinating code execution, artifact preservation, and teardown."""
import hashlib
import logging
import os
import shutil
import uuid
from typing import Any, Dict, List, Optional, Tuple

from sandbox.limits import SandboxLimits
from sandbox.runner import ExecutionResult, SandboxRunner
from sandbox.filesystem import SandboxWorkspace

logger = logging.getLogger("nova.sandbox.manager")


class SandboxManager:
    """High-level coordinator managing safe sandbox runs, artifact persistence, and cleanup."""

    def __init__(
        self,
        limits: Optional[SandboxLimits] = None,
        generated_artifacts_dir: str = "data/generated",
    ):
        self.limits = limits or SandboxLimits()
        self.generated_artifacts_dir = os.path.abspath(generated_artifacts_dir)
        os.makedirs(self.generated_artifacts_dir, exist_ok=True)
        self.runner = SandboxRunner(limits=self.limits)

    async def run_code(
        self,
        code: str,
        input_file_paths: Optional[List[str]] = None,
        timeout_seconds: Optional[float] = None,
    ) -> Tuple[ExecutionResult, List[Dict[str, Any]]]:
        """Execute code safely and preserve generated output files.
        
        Returns:
            (ExecutionResult, list_of_saved_artifacts_metadata)
        """
        code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
        logger.info(f"Initiating sandbox execution (hash={code_hash[:10]}, files={len(input_file_paths or [])})")

        workspace = SandboxWorkspace()
        saved_artifacts: List[Dict[str, Any]] = []

        try:
            # Provision files
            if input_file_paths:
                for f_path in input_file_paths:
                    if os.path.exists(f_path):
                        workspace.provision_file(f_path)

            script_path = workspace.write_script(code)

            # Run execution
            result = await self.runner.execute(
                code=code,
                input_files=input_file_paths,
                timeout_seconds=timeout_seconds,
            )

            # Move any generated output files to persistent storage
            if result.generated_files:
                for temp_file in result.generated_files:
                    if os.path.exists(temp_file):
                        orig_name = os.path.basename(temp_file)
                        unique_art_id = str(uuid.uuid4())
                        ext = os.path.splitext(orig_name)[1]
                        art_filename = f"gen_{unique_art_id[:8]}_{orig_name}"
                        dest_path = os.path.join(self.generated_artifacts_dir, art_filename)

                        shutil.copy2(temp_file, dest_path)
                        size_bytes = os.path.getsize(dest_path)

                        mime_type = "image/png" if ext.lower() == ".png" else "application/octet-stream"
                        if ext.lower() == ".csv":
                            mime_type = "text/csv"
                        elif ext.lower() == ".json":
                            mime_type = "application/json"

                        saved_artifacts.append({
                            "id": unique_art_id,
                            "filename": orig_name,
                            "stored_filename": art_filename,
                            "storage_path": dest_path,
                            "mime_type": mime_type,
                            "size_bytes": size_bytes,
                        })

            return result, saved_artifacts

        finally:
            # Ensure workspace is destroyed
            workspace.cleanup()
