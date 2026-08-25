"""Critic module for identifying flaws, missing requirements, and unverified claims."""
import re
from typing import Any, Dict, List, Optional

from backend.app.evaluation.models import Evidence, Issue, Requirement


class Critic:
    """Critiques agent outputs against evidence and requirements to spot quality defects."""

    @staticmethod
    def critique(
        candidate_response: str,
        evidence: List[Evidence],
        requirements: List[Requirement],
        observations: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Issue]:
        """Perform deterministic quality critique on candidate response."""
        issues: List[Issue] = []

        # 1. Check for empty or excessively short response
        cleaned_response = (candidate_response or "").strip()
        if not cleaned_response:
            issues.append(
                Issue(
                    issue_type="empty_response",
                    severity="critical",
                    description="The agent produced an empty or null response.",
                    suggested_fix="Generate a comprehensive answer addressing the user's objective.",
                )
            )
            return issues

        if len(cleaned_response) < 15 and not any(w in cleaned_response.lower() for w in ["yes", "no", "done", "ok"]):
            issues.append(
                Issue(
                    issue_type="insufficient_detail",
                    severity="high",
                    description="The response is unusually short and likely incomplete.",
                    suggested_fix="Expand the explanation with pertinent supporting details.",
                )
            )

        # 2. Check for unmet required requirements
        for req in requirements:
            if req.required and req.status in ("missing", "failed"):
                issues.append(
                    Issue(
                        issue_type="missing_requirement",
                        severity="high" if req.required else "medium",
                        description=f"Requirement not satisfied: '{req.description}'",
                        suggested_fix=f"Ensure '{req.description}' is addressed in the final output.",
                    )
                )

        # 3. Check for tool execution failures in evidence
        for ev in evidence:
            if ev.evidence_type.value == "tool_result" and not ev.metadata.get("success", True):
                tool_name = ev.metadata.get("tool_name", "tool")
                issues.append(
                    Issue(
                        issue_type="tool_failure",
                        severity="medium",
                        description=f"Tool execution for '{tool_name}' failed during task processing.",
                        evidence_id=ev.id,
                        suggested_fix=f"Retry tool '{tool_name}' with revised parameters or provide fallback.",
                    )
                )
            elif ev.evidence_type.value == "code_output" and not ev.metadata.get("success", True):
                exit_code = ev.metadata.get("exit_code", 1)
                stderr = ev.metadata.get("stderr", "")
                issues.append(
                    Issue(
                        issue_type="code_execution_failure",
                        severity="high",
                        description=f"Python code execution failed with exit code {exit_code}: {stderr[:120]}",
                        evidence_id=ev.id,
                        suggested_fix="Debug the Python script syntax/imports and re-execute.",
                    )
                )

        # 4. Check for obvious hallucination flags / unresolved placeholders
        hallucination_placeholders = ["[TODO]", "[INSERT", "[PLACEHOLDER]", "<insert", "<your-key>", "lorem ipsum"]
        for placeholder in hallucination_placeholders:
            if placeholder.lower() in cleaned_response.lower():
                issues.append(
                    Issue(
                        issue_type="unresolved_placeholder",
                        severity="critical",
                        description=f"Response contains unresolved placeholder: '{placeholder}'",
                        suggested_fix="Replace all template placeholders with real computed or verified content.",
                    )
                )

        # 5. Check if observations show errors that the response claimed succeeded
        if observations:
            for obs in observations:
                if not obs.get("success", True) and obs.get("error"):
                    err_text = str(obs.get("error", ""))
                    # If response claims "successfully executed" while tool errored
                    if "success" in cleaned_response.lower() and len(err_text) > 0 and len(evidence) <= 1:
                        issues.append(
                            Issue(
                                issue_type="unverified_success_claim",
                                severity="high",
                                description="Response asserts success despite underlying tool errors.",
                                suggested_fix="Acknowledge the tool issue or retry the failed operation.",
                            )
                        )
                        break

        return issues
