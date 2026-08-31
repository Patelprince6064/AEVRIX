import json
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum

from backend.app.workflows.definition import ConditionConfig
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class ConditionEvaluator:
    """Evaluates a single condition against current and previous state."""

    @staticmethod
    def evaluate(condition: ConditionConfig, current_value: Any, previous_state: Optional[Dict] = None) -> bool:
        """Evaluate condition. Returns True if condition is met."""
        ctype = condition.condition_type
        target_val = condition.value
        
        if ctype == "equals":
            return current_value == target_val
        elif ctype == "not_equals":
            return current_value != target_val
        elif ctype == "greater_than":
            try:
                return float(current_value) > float(target_val)
            except (ValueError, TypeError):
                return False
        elif ctype == "less_than":
            try:
                return float(current_value) < float(target_val)
            except (ValueError, TypeError):
                return False
        elif ctype == "contains":
            return str(target_val) in str(current_value) if current_value else False
        elif ctype == "not_contains":
            return str(target_val) not in str(current_value) if current_value else True
        elif ctype == "changed":
            if previous_state is None:
                return True
            prev_val = previous_state.get("value")
            return current_value != prev_val
        elif ctype == "appeared":
            return previous_state is None and current_value is not None
        elif ctype == "disappeared":
            return previous_state is not None and current_value is None
        elif ctype == "threshold_crossed":
            if previous_state is None:
                return False
            try:
                prev_val = float(previous_state.get("value", 0))
                curr_val = float(current_value)
                threshold = float(target_val)
                return (prev_val < threshold and curr_val >= threshold) or (prev_val >= threshold and curr_val < threshold)
            except (ValueError, TypeError):
                return False
        elif ctype == "new_item":
            if previous_state is None:
                return current_value is not None
            prev_items = previous_state.get("items", [])
            curr_items = current_value if isinstance(current_value, list) else []
            return len(curr_items) > len(prev_items)
        elif ctype == "status_changed":
            if previous_state is None:
                return True
            return current_value != previous_state.get("value")
        
        return False


class ConditionEngine:
    """Manages condition checking for workflows with debouncing."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self._last_check_times: Dict[str, datetime] = {}
        self._last_triggered_times: Dict[str, datetime] = {}
        self._check_count: Dict[str, int] = {}
        self._evaluator = ConditionEvaluator()

    async def should_check(self, condition_id: str, check_interval_minutes: int = 15) -> bool:
        """Determine if enough time has passed since last check."""
        now = datetime.now(tz=timezone.utc)
        last_check = self._last_check_times.get(condition_id)
        
        if last_check is None:
            return True
        
        elapsed = (now - last_check).total_seconds() / 60.0
        return elapsed >= check_interval_minutes

    async def should_trigger(self, condition_id: str, debounce_minutes: int = 30) -> bool:
        """Determine if enough time has passed since last trigger (debouncing)."""
        now = datetime.now(tz=timezone.utc)
        last_triggered = self._last_triggered_times.get(condition_id)
        
        if last_triggered is None:
            return True
        
        elapsed = (now - last_triggered).total_seconds() / 60.0
        return elapsed >= debounce_minutes

    async def check_condition(self, condition: ConditionConfig, current_value: Any, previous_state: Optional[Dict] = None) -> Dict[str, Any]:
        """Check a condition and return result with state info."""
        condition_id = f"{condition.condition_type}_{condition.target}"
        
        if not await self.should_check(condition_id, condition.check_interval_minutes):
            return {"triggered": False, "reason": "check_interval_not_reached"}
        
        # Rate limiting
        hour_key = f"{condition_id}_{datetime.now(tz=timezone.utc).hour}"
        count = self._check_count.get(hour_key, 0)
        if count >= self.settings.MAX_CONDITION_CHECKS_PER_HOUR:
            return {"triggered": False, "reason": "rate_limit_exceeded"}
        self._check_count[hour_key] = count + 1
        
        # Record check time
        self._last_check_times[condition_id] = datetime.now(tz=timezone.utc)
        
        # Evaluate
        is_met = self._evaluator.evaluate(condition, current_value, previous_state)
        
        if not is_met:
            return {"triggered": False, "reason": "condition_not_met"}
        
        # Check debouncing
        if not await self.should_trigger(condition_id, condition.debounce_minutes):
            return {"triggered": False, "reason": "debounce_active"}
        
        # Record trigger
        self._last_triggered_times[condition_id] = datetime.now(tz=timezone.utc)
        
        # Build new state
        new_state = {
            "value": current_value,
            "checked_at": datetime.now(tz=timezone.utc).isoformat(),
            "triggered": True,
        }
        if isinstance(current_value, list):
            new_state["items"] = current_value
        
        return {"triggered": True, "new_state": new_state}

    async def check_workflow_conditions(self, conditions: List[ConditionConfig], get_value_func) -> Dict[str, Any]:
        """Check all conditions for a workflow. Returns overall result."""
        if not conditions:
            return {"all_met": True, "results": []}
        
        results = []
        all_met = True
        
        for condition in conditions:
            try:
                current_value = await get_value_func(condition.target)
                result = await self.check_condition(condition, current_value)
                results.append({"condition": condition.condition_type, "target": condition.target, **result})
                if not result.get("triggered", False):
                    all_met = False
            except Exception as e:
                logger.error(f"Error checking condition {condition.condition_type}: {e}")
                results.append({"condition": condition.condition_type, "target": condition.target, "triggered": False, "error": str(e)})
                all_met = False
        
        return {"all_met": all_met, "results": results}

    def get_check_stats(self) -> Dict[str, Any]:
        """Get condition checking statistics."""
        return {
            "total_conditions_checked": len(self._last_check_times),
            "total_triggers_fired": len(self._last_triggered_times),
            "check_counts_this_hour": sum(self._check_count.values()),
        }
