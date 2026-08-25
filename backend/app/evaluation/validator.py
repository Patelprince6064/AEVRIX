"""Artifact and side-effect validator (files, memory writes, documents)."""
import os
from typing import Any, Dict, Optional

from backend.app.evaluation.models import VerificationResult, VerificationState


class ArtifactValidator:
    """Validates real filesystem artifacts, generated files, and persistent state side-effects."""

    @staticmethod
    def validate_file_on_disk(
        file_path: str,
        expected_min_bytes: int = 1,
    ) -> VerificationResult:
        """Check if an output file was genuinely written to the filesystem and is non-empty."""
        if not file_path or not os.path.exists(file_path):
            return VerificationResult(
                claim=f"Artifact exists: {os.path.basename(file_path) if file_path else 'unknown'}",
                state=VerificationState.UNSUPPORTED,
                confidence=0.0,
                reason=f"File not found on disk at path: {file_path}",
            )

        try:
            size = os.path.getsize(file_path)
            if size < expected_min_bytes:
                return VerificationResult(
                    claim=f"Artifact non-empty: {os.path.basename(file_path)}",
                    state=VerificationState.CONTRADICTED,
                    confidence=0.0,
                    reason=f"File exists but is empty (0 bytes).",
                    metadata={"size_bytes": size},
                )

            return VerificationResult(
                claim=f"Artifact valid: {os.path.basename(file_path)}",
                state=VerificationState.VERIFIED,
                confidence=1.0,
                reason=f"File exists and is valid ({size} bytes).",
                metadata={"size_bytes": size, "path": file_path},
            )
        except Exception as e:
            return VerificationResult(
                claim=f"Artifact accessible: {file_path}",
                state=VerificationState.UNCERTAIN,
                confidence=0.2,
                reason=f"Error inspecting file on disk: {str(e)}",
            )

    @staticmethod
    def validate_memory_persistence(
        memory_result: Dict[str, Any],
    ) -> VerificationResult:
        """Validate that a memory extraction or update completed cleanly."""
        if not memory_result:
            return VerificationResult(
                claim="Memory persisted",
                state=VerificationState.UNCERTAIN,
                confidence=0.3,
                reason="No memory result returned.",
            )

        status = memory_result.get("status")
        stored_count = memory_result.get("stored_count", 0)

        if status == "success" or stored_count > 0:
            return VerificationResult(
                claim="Memory persisted",
                state=VerificationState.VERIFIED,
                confidence=1.0,
                reason=f"Successfully stored {stored_count} memory items.",
                metadata=memory_result,
            )
        elif status == "no_memories_found":
            return VerificationResult(
                claim="Memory persisted",
                state=VerificationState.PARTIALLY_VERIFIED,
                confidence=0.8,
                reason="No new memorable facts in turn.",
                metadata=memory_result,
            )
        else:
            return VerificationResult(
                claim="Memory persisted",
                state=VerificationState.UNSUPPORTED,
                confidence=0.1,
                reason=f"Memory persistence reported error: {memory_result.get('error', 'unknown')}",
                metadata=memory_result,
            )
