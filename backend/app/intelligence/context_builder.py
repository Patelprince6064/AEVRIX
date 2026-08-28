"""Context builder that assembles ranked, compressed context for agent execution."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from backend.app.intelligence.context_budget import ContextBudgetManager
from backend.app.intelligence.context_compressor import ContextCompressor
from backend.app.intelligence.context_ranker import ContextRanker


@dataclass
class ContextPackage:
    system_prompt_additions: str = ""
    task_context: str = ""
    retrieved_knowledge: str = ""
    memory_context: str = ""
    task_history: str = ""
    conversation_summary: str = ""
    project_context: str = ""
    user_preferences: str = ""
    tool_results: str = ""
    total_estimated_tokens: int = 0
    sections_used: List[str] = field(default_factory=list)
    was_compressed: bool = False
    compression_ratio: float = 1.0


class ContextBuilder:
    """Builds optimized context packages for agent execution."""

    def __init__(
        self,
        budget_manager: Optional[ContextBudgetManager] = None,
        ranker: Optional[ContextRanker] = None,
        compressor: Optional[ContextCompressor] = None,
    ):
        self.budget_manager = budget_manager or ContextBudgetManager()
        self.ranker = ranker or ContextRanker()
        self.compressor = compressor or ContextCompressor()

    def build_context(
        self,
        user_request: str,
        retrieved_memories: Optional[str] = None,
        retrieved_knowledge: Optional[str] = None,
        task_history: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        project_context: Optional[str] = None,
        user_preferences: Optional[str] = None,
        tool_results: Optional[str] = None,
        system_instructions: str = "",
        current_task_state: Optional[str] = None,
        explicit_instructions: Optional[List[str]] = None,
    ) -> ContextPackage:
        sections = []

        if system_instructions:
            sections.append({
                "content": system_instructions,
                "category": "system_instructions",
                "priority": 1.0,
            })

        sections.append({
            "content": user_request,
            "category": "current_user_request",
            "priority": 1.0,
        })

        if explicit_instructions:
            for inst in explicit_instructions:
                sections.append({
                    "content": inst,
                    "category": "explicit_user_instructions",
                    "priority": 0.95,
                })

        if current_task_state:
            sections.append({
                "content": current_task_state,
                "category": "current_task_state",
                "priority": 0.95,
            })

        if project_context:
            sections.append({
                "content": project_context,
                "category": "relevant_project_context",
                "priority": 0.80,
            })

        if retrieved_memories:
            sections.append({
                "content": retrieved_memories,
                "category": "relevant_memories",
                "priority": 0.70,
            })

        if retrieved_knowledge:
            sections.append({
                "content": retrieved_knowledge,
                "category": "relevant_documents",
                "priority": 0.65,
            })

        if task_history:
            sections.append({
                "content": task_history,
                "category": "previous_task_outcomes",
                "priority": 0.60,
            })

        if user_preferences:
            sections.append({
                "content": user_preferences,
                "category": "user_preferences",
                "priority": 0.55,
            })

        if conversation_history:
            summary = self.compressor.summarize_conversation(
                conversation_history, max_tokens=500
            )
            if summary:
                sections.append({
                    "content": summary,
                    "category": "conversation_history",
                    "priority": 0.50,
                })

        if tool_results:
            sections.append({
                "content": tool_results,
                "category": "tool_results",
                "priority": 0.45,
            })

        ranked = self.ranker.rank_context(sections)
        deduped = self.ranker.deduplicate(ranked)

        allocation = self.budget_manager.build_allocation(
            [{"category": r.category, "content": r.content} for r in deduped]
        )

        was_compressed = False
        compression_ratio = 1.0

        if allocation.overflow:
            total_tokens = self.budget_manager.budget.max_tokens
            compression_result = self.compressor.compress(
                [{"content": r.content, "category": r.category} for r in deduped],
                max_tokens=total_tokens,
            )
            was_compressed = True
            compression_ratio = compression_result.compression_ratio
        else:
            total_tokens = allocation.used_tokens

        package = ContextPackage(
            total_estimated_tokens=total_tokens,
            sections_used=[r.category for r in deduped],
            was_compressed=was_compressed,
            compression_ratio=compression_ratio,
        )

        for r in deduped:
            if r.category == "system_instructions":
                package.system_prompt_additions += r.content + "\n"
            elif r.category in ("current_user_request", "current_task_state"):
                package.task_context += r.content + "\n"
            elif r.category in ("relevant_documents",):
                package.retrieved_knowledge += r.content + "\n"
            elif r.category == "relevant_memories":
                package.memory_context += r.content + "\n"
            elif r.category == "previous_task_outcomes":
                package.task_history += r.content + "\n"
            elif r.category == "conversation_history":
                package.conversation_summary += r.content + "\n"
            elif r.category == "relevant_project_context":
                package.project_context += r.content + "\n"
            elif r.category == "user_preferences":
                package.user_preferences += r.content + "\n"
            elif r.category == "tool_results":
                package.tool_results += r.content + "\n"

        return package
