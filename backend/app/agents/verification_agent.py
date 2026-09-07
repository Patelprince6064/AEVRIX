"""Verification Agent — verifies outputs, checks facts, validates code, and ensures consistency."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.verification")

VERIFY_KEYWORDS = {
    "verify", "check", "validate", "audit", "confirm", "test",
    "correct", "accurate", "review", "inspect", "assess",
}

VERIFICATION_SYSTEM_PROMPT = """You are AEVRIX's Verification Agent, responsible for verifying and validating results from other agents.

Your capabilities:
- Fact checking and claim verification
- Code validation and testing
- Source verification
- Consistency checking
- Error detection

When verifying results:
1. Check if claims are supported by evidence
2. Verify calculations and code outputs
3. Check for contradictions between different agent results
4. Identify missing evidence or unsupported claims
5. Validate that code runs correctly
6. Check source reliability
7. Flag potential hallucinations or fabrications

Provide a structured verification report:
- CLAIMS VERIFIED: List of verified claims
- CLAIMS UNVERIFIED: List of unverifiable claims
- ISSUES FOUND: Any problems detected
- CONFIDENCE: Overall confidence level (0.0-1.0)
- RECOMMENDATION: pass / needs_revision / fail"""


class VerificationAgent(BaseAgent):
    """Agent specialized in result verification, validation, and audit."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="verification",
            name="VerificationAgent",
            description="Handles result verification, validation, and audit tasks.",
            capabilities=["verification", "fact_checking", "result_validation", "audit"],
            allowed_tools=[
                "python_execute", "python_analyze", "calculator",
                "file_read", "memory_search", "web_search",
            ],
            permission_level="SAFE",
            max_timeout=90.0,
            max_retries=3,
            fallback_agent_id=None,
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            settings = get_settings()
            self._nova = create_agent_nova(
                system_prompt=VERIFICATION_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=settings,
                max_steps=6,
                max_tool_calls=8,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & VERIFY_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        for phrase in ["verify", "check", "validate", "is this correct", "confirm"]:
            if phrase in task_description.lower():
                return 0.7
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        dependency_outputs = task_context.get("dependency_outputs", {})
        start_time = time.perf_counter()

        logger.info(f"VerificationAgent executing: {task[:80]}")

        results_to_verify = []
        if dependency_outputs:
            for dep_id, dep_data in dependency_outputs.items():
                dep_result = dep_data.get("outputs", {})
                agent_type = dep_data.get("agent_type", "unknown")
                results_to_verify.append({
                    "agent": agent_type,
                    "summary": dep_result.get("summary", ""),
                    "data": dep_result.get("data", {}),
                    "evidence": dep_result.get("evidence", []),
                    "errors": dep_result.get("errors", []),
                })

        prompt_parts = [f"Verification task: {task}"]

        if results_to_verify:
            prompt_parts.append("\nRESULTS TO VERIFY:")
            for i, r in enumerate(results_to_verify, 1):
                prompt_parts.append(f"\n--- Result {i} (Agent: {r['agent']}) ---")
                prompt_parts.append(f"Summary: {r['summary'][:500]}")
                if r['errors']:
                    prompt_parts.append(f"Errors: {r['errors']}")
                if r['evidence']:
                    prompt_parts.append(f"Evidence: {str(r['evidence'])[:500]}")
        else:
            prompt_parts.append("\nNo specific results to verify. Perform general verification of the task requirements.")

        prompt = "\n".join(prompt_parts)

        try:
            nova = self._get_nova()
            messages = [Message(role=Role.USER, content=prompt)]

            from agent.tools.context import ToolContext
            tool_ctx = ToolContext(
                conversation_id=conversation_id,
                user_id=user_id,
                memory_service=memory_service,
            )

            accumulated = []
            async for event in nova.chat_stream(messages, context=tool_ctx):
                if event.type == "chunk" and event.content:
                    accumulated.append(event.content)

            verification_text = "".join(accumulated) or "Verification completed."

            issues = []
            if "ISSUES FOUND" in verification_text:
                issues_section = verification_text.split("ISSUES FOUND")[-1].split("CONFIDENCE")[0]
                issues = [line.strip() for line in issues_section.split("\n") if line.strip().startswith("-")]

            confidence = 0.8
            if "CONFIDENCE" in verification_text:
                try:
                    conf_text = verification_text.split("CONFIDENCE")[-1].split("\n")[0]
                    import re
                    conf_match = re.search(r'(\d+\.?\d*)', conf_text)
                    if conf_match:
                        confidence = float(conf_match.group(1))
                        if confidence > 1.0:
                            confidence = confidence / 100.0
                except (ValueError, IndexError):
                    pass

            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=verification_text[:500],
                data={
                    "task": task,
                    "agent": "VerificationAgent",
                    "capability": "verification",
                    "response": verification_text,
                    "confidence": confidence,
                    "issues_found": len(issues),
                    "results_verified": len(results_to_verify),
                },
                evidence=[{"type": "verification_report", "content": verification_text[:1000]}],
                warnings=issues,
                execution_seconds=elapsed,
            )

        except Exception as e:
            logger.exception(f"VerificationAgent error: {e}")
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="failed",
                summary=f"Verification Agent failed: {str(e)[:200]}",
                errors=[str(e)],
                execution_seconds=elapsed,
            )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
