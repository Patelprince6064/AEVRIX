"""Task evaluation and requirement coverage analysis."""
import re
from typing import Any, Dict, List, Optional

from backend.app.evaluation.models import Evidence, Requirement


class TaskEvaluator:
    """Evaluates whether all extracted user requirements were satisfied by the agent's work."""

    @staticmethod
    def extract_requirements(
        user_goal: str,
        plan: Optional[Dict[str, Any]] = None,
    ) -> List[Requirement]:
        """Extract explicit requirements from user goal and plan steps deterministically."""
        requirements: List[Requirement] = []

        # 1. Base requirement from user goal
        cleaned_goal = user_goal.strip()
        if cleaned_goal:
            requirements.append(
                Requirement(
                    description=f"Address primary objective: {cleaned_goal}",
                    requirement_type="functional",
                    required=True,
                )
            )

        # 2. Extract specific format / constraint requirements
        goal_lower = cleaned_goal.lower()

        # Check for calculation requirement
        if any(w in goal_lower for w in ["calculate", "sum", "average", "compute", "solve", "formula"]):
            requirements.append(
                Requirement(
                    description="Perform accurate mathematical calculation or computation",
                    requirement_type="calculation",
                    required=True,
                )
            )

        # Check for code execution / script requirement
        if any(w in goal_lower for w in ["write a script", "run code", "python", "code execution", "generate script"]):
            requirements.append(
                Requirement(
                    description="Execute Python code and verify clean termination",
                    requirement_type="code_execution",
                    required=True,
                )
            )

        # Check for file output requirement
        if any(w in goal_lower for w in ["save to", "create a file", "export csv", "export json", "generate report", "download"]):
            requirements.append(
                Requirement(
                    description="Produce and validate output file/artifact",
                    requirement_type="artifact",
                    required=True,
                )
            )

        # Check for citation/source requirement
        if any(w in goal_lower for w in ["cite sources", "provide sources", "references", "source urls", "search online"]):
            requirements.append(
                Requirement(
                    description="Provide verified source references or web citations",
                    requirement_type="citation",
                    required=True,
                )
            )

        # 3. Extract sub-goals from plan steps if available
        if plan and isinstance(plan, dict):
            steps = plan.get("steps", [])
            for step in steps:
                desc = step.get("description", "").strip()
                if desc and len(desc) > 5 and not any(r.description == desc for r in requirements):
                    requirements.append(
                        Requirement(
                            description=desc,
                            requirement_type="plan_step",
                            required=False,
                        )
                    )

        return requirements

    @staticmethod
    def evaluate_requirements(
        requirements: List[Requirement],
        candidate_response: str,
        evidence: List[Evidence],
        observations: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Requirement]:
        """Check requirement fulfillment against captured evidence and response text."""
        response_lower = (candidate_response or "").lower()

        for req in requirements:
            req_type = req.requirement_type

            if req_type == "calculation":
                # Has calculation evidence or numbers in response
                has_calc_ev = any(e.evidence_type.value == "calculation" for e in evidence)
                has_digits = bool(re.search(r"\b\d+(\.\d+)?\b", candidate_response))
                if has_calc_ev or has_digits:
                    req.status = "satisfied"
                else:
                    req.status = "missing"

            elif req_type == "code_execution":
                code_evs = [e for e in evidence if e.evidence_type.value == "code_output"]
                if any(e.metadata.get("success") for e in code_evs):
                    req.status = "satisfied"
                elif code_evs:
                    req.status = "failed"
                else:
                    req.status = "satisfied" if "```python" in candidate_response or "def " in candidate_response else "missing"

            elif req_type == "artifact":
                file_evs = [e for e in evidence if e.evidence_type.value == "file"]
                if file_evs:
                    req.status = "satisfied"
                elif any(kw in response_lower for kw in ["file created", "saved to", "exported", "download"]):
                    req.status = "satisfied"
                else:
                    req.status = "missing"

            elif req_type == "citation":
                has_web = any(e.evidence_type.value == "web_source" for e in evidence)
                has_urls = bool(re.search(r"https?://\S+", candidate_response))
                has_brackets = bool(re.search(r"\[\d+\]", candidate_response))
                if has_web or has_urls or has_brackets:
                    req.status = "satisfied"
                else:
                    req.status = "missing"

            else:
                # General functional requirement
                if candidate_response and len(candidate_response.strip()) >= 10:
                    req.status = "satisfied"
                else:
                    req.status = "missing"

        return requirements
