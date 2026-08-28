"""Token estimation and context budget management."""
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ContextBudget:
    max_tokens: int = 12000
    system_tokens: int = 2000
    current_task_tokens: int = 3000
    retrieved_knowledge_tokens: int = 3000
    memory_tokens: int = 1500
    tool_result_tokens: int = 2000
    conversation_history_tokens: int = 2500
    reserved_tokens: int = 500

    @property
    def available_tokens(self) -> int:
        used = (
            self.system_tokens
            + self.current_task_tokens
            + self.retrieved_knowledge_tokens
            + self.memory_tokens
            + self.tool_result_tokens
            + self.conversation_history_tokens
        )
        return max(0, self.max_tokens - used - self.reserved_tokens)


@dataclass
class TokenEstimate:
    text: str
    token_count: int
    priority: float
    category: str


@dataclass
class BudgetAllocation:
    total_tokens: int
    used_tokens: int
    remaining_tokens: int
    allocations: Dict[str, int] = field(default_factory=dict)
    overflow: bool = False
    overflow_items: List[str] = field(default_factory=list)


class ContextBudgetManager:
    """Manages token budgets for context assembly."""

    CHARS_PER_TOKEN = 4.0

    PRIORITY_LEVELS = {
        "system_instructions": 1.0,
        "current_user_request": 1.0,
        "current_task_state": 0.95,
        "explicit_user_instructions": 0.95,
        "security_constraints": 1.0,
        "approval_requirements": 1.0,
        "relevant_project_context": 0.80,
        "relevant_memories": 0.70,
        "relevant_documents": 0.65,
        "previous_task_outcomes": 0.60,
        "conversation_history": 0.50,
        "general_knowledge": 0.40,
    }

    def __init__(self, budget: Optional[ContextBudget] = None):
        self.budget = budget or ContextBudget()

    def estimate_tokens(self, text: str) -> int:
        if not text:
            return 0
        return max(1, int(len(text) / self.CHARS_PER_TOKEN))

    def build_allocation(
        self,
        sections: List[Dict[str, str]],
    ) -> BudgetAllocation:
        total = self.budget.max_tokens
        used = 0
        allocations: Dict[str, int] = {}
        overflow_items: List[str] = []

        priority_sections = []
        for s in sections:
            category = s.get("category", "general")
            priority = self.PRIORITY_LEVELS.get(category, 0.5)
            tokens = self.estimate_tokens(s.get("content", ""))
            priority_sections.append((category, tokens, priority))

        priority_sections.sort(key=lambda x: x[2], reverse=True)

        for category, tokens, priority in priority_sections:
            if used + tokens <= total:
                allocations[category] = allocations.get(category, 0) + tokens
                used += tokens
            else:
                remaining = total - used
                if remaining > 100 and priority >= 0.7:
                    allocations[category] = allocations.get(category, 0) + remaining
                    used += remaining
                else:
                    overflow_items.append(category)

        return BudgetAllocation(
            total_tokens=total,
            used_tokens=used,
            remaining_tokens=max(0, total - used),
            allocations=allocations,
            overflow=len(overflow_items) > 0,
            overflow_items=overflow_items,
        )

    def truncate_to_budget(self, text: str, max_tokens: int) -> str:
        current_tokens = self.estimate_tokens(text)
        if current_tokens <= max_tokens:
            return text
        max_chars = int(max_tokens * self.CHARS_PER_TOKEN)
        truncated = text[:max_chars]
        last_period = truncated.rfind(".")
        if last_period > max_chars * 0.6:
            truncated = truncated[: last_period + 1]
        return truncated + " [truncated]"

    def allocate_by_priority(
        self,
        items: List[Dict],
        total_budget: int,
    ) -> List[Dict]:
        sorted_items = sorted(items, key=lambda x: x.get("priority", 0.5), reverse=True)
        remaining = total_budget
        allocated = []

        for item in sorted_items:
            tokens = self.estimate_tokens(item.get("content", ""))
            if tokens <= remaining:
                allocated.append(item)
                remaining -= tokens
            elif remaining > 100:
                item_copy = dict(item)
                item_copy["content"] = self.truncate_to_budget(item_copy.get("content", ""), remaining)
                item_copy["truncated"] = True
                allocated.append(item_copy)
                remaining = 0
                break

        return allocated
