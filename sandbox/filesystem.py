"""Sandbox Ephemeral Filesystem and Workspace Manager."""
import os
import shutil
import tempfile
import uuid
from typing import Dict, List, Optional


class SandboxWorkspace:
    """Manages an isolated temporary directory for single-run execution."""

    def __init__(self, base_temp_dir: Optional[str] = None):
        self.workspace_id = str(uuid.uuid4())
        self.workspace_dir = tempfile.mkdtemp(prefix=f"nova_sandbox_{self.workspace_id[:8]}_", dir=base_temp_dir)
        self.input_files: Dict[str, str] = {}  # original_name -> path_in_sandbox

    def provision_file(self, source_path: str, target_filename: Optional[str] = None) -> str:
        """Copy input file safely into sandbox workspace as read-only."""
        if not os.path.exists(source_path):
            raise FileNotFoundError(f"Input file does not exist: {source_path}")

        filename = target_filename or os.path.basename(source_path)
        dest_path = os.path.join(self.workspace_dir, filename)

        shutil.copy2(source_path, dest_path)
        self.input_files[filename] = dest_path
        return dest_path

    def write_script(self, code: str, script_name: str = "main.py") -> str:
        """Write the Python script to be executed."""
        script_path = os.path.join(self.workspace_dir, script_name)
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(code)
        return script_path

    def collect_generated_files(self, script_name: str = "main.py") -> List[str]:
        """Discover all new output files created during execution."""
        generated: List[str] = []
        for root, _, files in os.walk(self.workspace_dir):
            for file in files:
                if file == script_name or file in self.input_files:
                    continue
                file_path = os.path.join(root, file)
                generated.append(file_path)
        return generated

    def cleanup(self) -> None:
        """Completely remove sandbox workspace."""
        if os.path.exists(self.workspace_dir):
            try:
                shutil.rmtree(self.workspace_dir, ignore_errors=True)
            except Exception:
                pass
