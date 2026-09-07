from typing import Dict, List, Optional, Tuple

from backend.app.agents.base import BaseAgent
from backend.app.agents.general_agent import GeneralAgent
from backend.app.agents.research_agent import ResearchAgent
from backend.app.agents.coding_agent import CodingAgent
from backend.app.agents.data_agent import DataAnalysisAgent
from backend.app.agents.file_agent import FileAgent
from backend.app.agents.browser_agent import BrowserAgent
from backend.app.agents.writing_agent import WritingAgent
from backend.app.agents.planning_agent import PlanningAgent
from backend.app.agents.verification_agent import VerificationAgent
from backend.app.agents.document_agent import DocumentAgent
from backend.app.agents.computer_agent import ComputerUseAgent
from backend.app.core.logging import logger


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: Dict[str, BaseAgent] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        agent_classes = {
            "general": GeneralAgent,
            "research": ResearchAgent,
            "coding": CodingAgent,
            "data_analysis": DataAnalysisAgent,
            "file": FileAgent,
            "browser": BrowserAgent,
            "writing": WritingAgent,
            "planning": PlanningAgent,
            "verification": VerificationAgent,
            "document": DocumentAgent,
            "computer_use": ComputerUseAgent,
        }
        for agent_id, agent_cls in agent_classes.items():
            try:
                agent = agent_cls()
                self._agents[agent_id] = agent
                logger.info("Registered agent: %s", agent_id)
            except Exception as e:
                logger.error("Failed to register agent %s: %s", agent_id, e)

    def register_agent(self, agent: BaseAgent) -> None:
        agent_id = agent.agent_id or agent.name.lower().replace("agent", "").rstrip("-")
        if agent_id in self._agents:
            raise ValueError(f"Agent with ID '{agent_id}' already exists.")
        self._agents[agent_id] = agent
        logger.info("Registered agent: %s", agent_id)

    def get_agent(self, agent_id: str) -> Optional[BaseAgent]:
        return self._agents.get(agent_id)

    def list_agents(self) -> List[BaseAgent]:
        return list(self._agents.values())

    def list_enabled_agents(self) -> List[BaseAgent]:
        return [a for a in self._agents.values() if a.enabled]

    def find_capable_agents(self, task_description: str) -> List[Tuple[BaseAgent, float]]:
        results: List[Tuple[BaseAgent, float]] = []
        for agent in self.list_enabled_agents():
            try:
                confidence = agent.can_handle(task_description)
                if confidence > 0:
                    results.append((agent, confidence))
            except Exception:
                continue
        results.sort(key=lambda x: x[1], reverse=True)
        return results

    def find_best_agent(self, task_description: str) -> Optional[BaseAgent]:
        capable = self.find_capable_agents(task_description)
        if capable:
            return capable[0][0]
        return None

    def disable_agent(self, agent_id: str) -> bool:
        agent = self._agents.get(agent_id)
        if agent is None:
            return False
        agent.enabled = False
        logger.info("Disabled agent: %s", agent_id)
        return True

    def enable_agent(self, agent_id: str) -> bool:
        agent = self._agents.get(agent_id)
        if agent is None:
            return False
        agent.enabled = True
        logger.info("Enabled agent: %s", agent_id)
        return True

    def get_agent_capabilities(self, agent_id: str) -> List[str]:
        agent = self._agents.get(agent_id)
        if agent is None:
            return []
        return list(agent.capabilities)

    def get_agent_tools(self, agent_id: str) -> List[str]:
        agent = self._agents.get(agent_id)
        if agent is None:
            return []
        return list(agent.allowed_tools)

    def has_agent(self, agent_id: str) -> bool:
        return agent_id in self._agents
