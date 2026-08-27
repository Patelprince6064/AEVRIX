"""Recovery strategies for computer-use failures."""
from typing import Any, Dict, List, Optional
from backend.app.computer_use.state import ComputerAction, ActionType, SessionStatus
from backend.app.core.logging import logger


class RecoveryManager:
    """Handles recovery from computer-use action failures."""

    MAX_RECOVERY_ATTEMPTS = 3

    def __init__(self):
        self._recovery_history: Dict[str, List[Dict]] = {}

    def handle_failure(self, session_id: str, action: ComputerAction,
                       error: str, observation: Optional[Dict] = None) -> Dict[str, Any]:
        history = self._recovery_history.setdefault(session_id, [])
        attempt_count = sum(1 for r in history if r.get("action_id") == action.id)
        if attempt_count >= self.MAX_RECOVERY_ATTEMPTS:
            return {"recovered": False, "strategy": "give_up",
                    "message": f"Max recovery attempts ({self.MAX_RECOVERY_ATTEMPTS}) exceeded"}
        strategy = self._select_strategy(action, error, observation, attempt_count)
        recovery_action = self._create_recovery_action(strategy, action, observation)
        history.append({
            "action_id": action.id, "attempt": attempt_count + 1,
            "strategy": strategy, "error": error,
        })
        return {"recovered": True, "strategy": strategy,
                "recovery_action": recovery_action.to_dict() if recovery_action else None,
                "message": f"Recovery strategy: {strategy}"}

    def _select_strategy(self, action: ComputerAction, error: str,
                         observation: Optional[Dict], attempt: int) -> str:
        error_lower = error.lower()
        if "timeout" in error_lower or "network" in error_lower:
            return "retry_with_delay"
        if "not found" in error_lower or "no such element" in error_lower:
            return "re_observe"
        if "permission" in error_lower or "denied" in error_lower:
            return "request_approval"
        if "stale" in error_lower or "detached" in error_lower:
            return "refresh_page"
        if "tab" in error_lower:
            return "switch_tab"
        if attempt == 0:
            return "retry"
        if attempt == 1:
            return "re_observe"
        return "ask_user"

    def _create_recovery_action(self, strategy: str, original: ComputerAction,
                                observation: Optional[Dict]) -> Optional[ComputerAction]:
        if strategy == "retry" or strategy == "retry_with_delay":
            return ComputerAction(
                action_type=original.action_type,
                target=original.target,
                parameters={**original.parameters, "_retry": True},
            )
        if strategy == "refresh_page":
            return ComputerAction(
                action_type=ActionType.RELOAD.value,
                parameters={},
            )
        if strategy == "re_observe":
            return ComputerAction(
                action_type=ActionType.SCREENSHOT.value,
                parameters={"purpose": "re_observe"},
            )
        if strategy == "switch_tab":
            return ComputerAction(
                action_type=ActionType.SWITCH_TAB.value,
                parameters={"tab_id": "default"},
            )
        return None

    def get_recovery_history(self, session_id: str) -> List[Dict]:
        return self._recovery_history.get(session_id, [])

    def clear_history(self, session_id: str) -> None:
        self._recovery_history.pop(session_id, None)
