"""Retry controller and recovery policy management."""
from typing import Dict, Optional

from backend.app.core.config import get_settings
from backend.app.evaluation.models import FailureType


class RetryController:
    """Decides if a failed or imperfect task should be automatically retried."""

    def __init__(
        self,
        max_agent_retries: Optional[int] = None,
        max_reflection_cycles: Optional[int] = None,
    ):
        settings = get_settings()
        self.max_agent_retries = max_agent_retries or settings.MAX_AGENT_RETRIES
        self.max_reflection_cycles = max_reflection_cycles or settings.MAX_REFLECTION_CYCLES

    def should_retry(
        self,
        failure_type: FailureType,
        current_attempt: int,
    ) -> bool:
        """Determine if a recovery retry is permitted based on attempt count and failure class."""
        if current_attempt >= self.max_agent_retries:
            return False

        # Non-retryable failure classes
        non_retryable = (
            FailureType.PERMISSION_ERROR,
            FailureType.UNSUPPORTED_REQUEST,
            FailureType.RESOURCE_LIMIT,
        )
        if failure_type in non_retryable:
            return False

        return True

    @staticmethod
    def get_recovery_strategy(failure_type: FailureType) -> str:
        """Map a diagnosed failure type to a concrete recovery prompt/strategy."""
        strategies = {
            FailureType.TOOL_ERROR: "Adjust tool parameters, handle missing inputs, or switch to alternative tool.",
            FailureType.VALIDATION_ERROR: "Ensure output file exists, has content, and conforms to required schema.",
            FailureType.DATA_ERROR: "Re-parse raw data and handle null/malformed records gracefully.",
            FailureType.CODE_ERROR: "Fix syntax or runtime errors in Python script and verify stdout in execution sandbox.",
            FailureType.NETWORK_ERROR: "Retry external web request or consult cached knowledge base.",
            FailureType.MISSING_INFORMATION: "Formulate follow-up research query to gather missing facts.",
            FailureType.VERIFICATION_FAILURE: "Re-evaluate calculations and correct claims to match verified observations.",
            FailureType.CONTRADICTION: "Reconcile contradictory statements and ensure uniform arithmetic conclusions.",
            FailureType.TIMEOUT: "Simplify task scope or execute in smaller, modular batches.",
        }
        return strategies.get(failure_type, "Perform self-correction on identified quality defects.")
