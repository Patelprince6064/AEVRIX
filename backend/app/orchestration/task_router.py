"""Task router that maps task descriptions to appropriate agents."""
import logging
from typing import Dict, List, Optional, Tuple

from backend.app.agents.registry import AgentRegistry

logger = logging.getLogger("nova.orchestration.router")

TASK_KEYWORDS: Dict[str, List[str]] = {
    "research": ["search", "research", "find", "investigate", "compare", "review", "survey", "source", "citation"],
    "coding": ["code", "python", "program", "debug", "fix", "function", "script", "compile", "test", "unit test"],
    "data_analysis": ["data", "csv", "analyze", "chart", "graph", "plot", "statistics", "visualize", "pandas", "dataset"],
    "file": ["file", "document", "create file", "generate", "read file", "write file", "save"],
    "browser": ["browse", "navigate", "scrape", "crawl", "open page", "website", "web page"],
    "writing": ["write", "summarize", "essay", "report", "article", "draft", "compose"],
    "planning": ["plan", "organize", "break down", "decompose", "strategy", "roadmap"],
    "verification": ["verify", "check", "validate", "audit", "confirm", "review"],
    "general": [],
}


class TaskRouter:
    """Routes task descriptions to appropriate agent types."""

    def __init__(self, registry: AgentRegistry) -> None:
        self.registry = registry

    def route(self, task_description: str) -> Tuple[str, float]:
        """Route a task description to the best agent type.

        Returns:
            Tuple of (agent_id, confidence)
        """
        capable = self.registry.find_capable_agents(task_description)
        if capable:
            best_agent, confidence = capable[0]
            if confidence >= 0.3:
                logger.info(f"Routed task to {best_agent.agent_id} (confidence={confidence:.2f})")
                return best_agent.agent_id, confidence

        logger.info("No confident match, falling back to general agent")
        return "general", 0.5

    def route_with_fallback(self, task_description: str) -> Tuple[str, float, Optional[str]]:
        """Route with fallback agent selection.

        Returns:
            Tuple of (primary_agent_id, confidence, fallback_agent_id)
        """
        primary_id, confidence = self.route(task_description)
        primary_agent = self.registry.get_agent(primary_id)
        fallback_id = primary_agent.fallback_agent_id if primary_agent else "general"
        return primary_id, confidence, fallback_id

    def needs_multi_agent(self, task_description: str) -> bool:
        """Determine if a task requires multi-agent orchestration."""
        task_lower = task_description.lower()

        conjunctions = [" and ", " then ", " also ", " additionally ", " furthermore "]
        conjunction_count = sum(1 for c in conjunctions if c in task_lower)

        domains_matched = 0
        for domain, keywords in TASK_KEYWORDS.items():
            if domain == "general":
                continue
            if any(kw in task_lower for kw in keywords):
                domains_matched += 1

        return domains_matched >= 2 or (conjunction_count >= 1 and domains_matched >= 2)

    def suggest_decomposition(self, task_description: str) -> List[Dict[str, str]]:
        """Suggest task decomposition based on keyword analysis.

        Returns list of suggested subtask dicts with 'description' and 'agent_hint'.
        """
        task_lower = task_description.lower()
        suggestions: List[Dict[str, str]] = []

        for domain, keywords in TASK_KEYWORDS.items():
            if domain == "general":
                continue
            if any(kw in task_lower for kw in keywords):
                suggestions.append({
                    "description": task_description,
                    "agent_hint": domain,
                })

        if not suggestions:
            suggestions.append({
                "description": task_description,
                "agent_hint": "general",
            })

        return suggestions
