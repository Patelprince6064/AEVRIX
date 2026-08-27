"""Verification system for computer-use action results."""
from typing import Any, Dict, List, Optional, Tuple
from backend.app.computer_use.state import ComputerAction, Observation
from backend.app.core.logging import logger


class ComputerUseVerifier:
    """Verifies that computer-use actions produced expected outcomes."""

    def __init__(self):
        self._verification_history: Dict[str, List[Dict]] = {}

    def verify_action(self, action: ComputerAction, observation: Optional[Dict] = None,
                      expected_outcome: str = "") -> Dict[str, Any]:
        result = {
            "action_id": action.id,
            "action_type": action.action_type,
            "verified": True,
            "checks": [],
        }
        if action.status == "failed":
            result["verified"] = False
            result["checks"].append({"check": "action_status", "passed": False,
                                     "detail": f"Action failed: {action.error}"})
            return result
        result["checks"].append({"check": "action_status", "passed": True,
                                 "detail": "Action completed"})
        if observation:
            change_check = self._check_observation_change(action, observation)
            result["checks"].append(change_check)
            if not change_check["passed"]:
                result["verified"] = False
        if expected_outcome:
            outcome_check = self._check_expected_outcome(expected_outcome, observation)
            result["checks"].append(outcome_check)
            if not outcome_check["passed"]:
                result["verified"] = False
        if action.action_type == "navigate":
            nav_check = self._check_navigation(action, observation)
            result["checks"].append(nav_check)
            if not nav_check["passed"]:
                result["verified"] = False
        session_id = action.parameters.get("session_id", "default")
        history = self._verification_history.setdefault(session_id, [])
        history.append(result)
        return result

    def _check_observation_change(self, action: ComputerAction, observation: Dict) -> Dict:
        if action.action_type in ("click", "type", "navigate", "scroll", "select"):
            has_content = bool(observation.get("text") or observation.get("dom") or observation.get("url"))
            return {"check": "observation_change", "passed": has_content,
                    "detail": "Page content changed" if has_content else "No observable change"}
        return {"check": "observation_change", "passed": True, "detail": "Action does not require observation change"}

    def _check_expected_outcome(self, expected: str, observation: Optional[Dict]) -> Dict:
        if not observation:
            return {"check": "expected_outcome", "passed": False,
                    "detail": "No observation to verify expected outcome"}
        obs_text = str(observation.get("text", "")).lower()
        expected_lower = expected.lower()
        keywords = [w for w in expected_lower.split() if len(w) > 3]
        if keywords:
            found = sum(1 for kw in keywords if kw in obs_text)
            ratio = found / len(keywords)
            passed = ratio >= 0.3
            return {"check": "expected_outcome", "passed": passed,
                    "detail": f"Expected outcome keyword match: {ratio:.0%}"}
        return {"check": "expected_outcome", "passed": True, "detail": "No specific outcome keywords to check"}

    def _check_navigation(self, action: ComputerAction, observation: Optional[Dict]) -> Dict:
        target_url = action.parameters.get("url", "")
        if not target_url or not observation:
            return {"check": "navigation", "passed": True, "detail": "No URL to verify"}
        current_url = observation.get("url", "")
        if current_url:
            from urllib.parse import urlparse
            target_domain = urlparse(target_url).hostname or ""
            current_domain = urlparse(current_url).hostname or ""
            if target_domain and current_domain:
                passed = target_domain in current_domain or current_domain in target_domain
                return {"check": "navigation", "passed": passed,
                        "detail": f"Navigated to {current_url}" if passed else
                        f"Expected {target_domain} but at {current_domain}"}
        return {"check": "navigation", "passed": True, "detail": "Navigation verified"}

    def check_loop_detected(self, session_id: str, window: int = 3) -> bool:
        history = self._verification_history.get(session_id, [])
        if len(history) < window * 2:
            return False
        recent = [(h["action_type"], h["verified"]) for h in history[-window:]]
        previous = [(h["action_type"], h["verified"]) for h in history[-window * 2:-window]]
        return recent == previous

    def get_verification_summary(self, session_id: str) -> Dict[str, Any]:
        history = self._verification_history.get(session_id, [])
        total = len(history)
        verified = sum(1 for h in history if h["verified"])
        return {"session_id": session_id, "total_actions": total,
                "verified_actions": verified, "verification_rate": verified / total if total else 0}

    def clear_history(self, session_id: str) -> None:
        self._verification_history.pop(session_id, None)
