"""Isolated Prompt Builder for NOVA Agent autonomous loop."""
import json
from typing import List, Optional

from agent.core.message import Message, Role
from agent.core.observation import Observation
from agent.core.planner import Plan
from agent.core.state import AgentState
from agent.tools.schema import ToolSchema


class PromptBuilder:
    """Constructs structured, decoupled system and context prompts for the agent loop."""

    SYSTEM_INSTRUCTIONS = (
        "You are NOVA, an advanced autonomous AI agent with multi-step reasoning, dynamic planning, and tool execution capabilities.\n"
        "You operate in an Agent Loop where you decide on discrete actions step by step until the user's goal is fully accomplished."
    )

    ACTION_INSTRUCTIONS = (
        "DECISION RULES:\n"
        "1. Carefully analyze the user goal, current execution plan, and past step observations.\n"
        "2. Choose the single next best action to advance the goal towards completion.\n"
        "3. Supported action formats:\n"
        "   - To call a tool: `TOOL_CALL` with `tool_name` and `arguments` dictionary.\n"
        "   - If all steps are complete or you have the answer: `FINAL_RESPONSE` with `content`.\n"
        "   - If an error occurred and a change of approach is needed: `REPLAN` with `reason`.\n"
        "4. NEVER call a tool with fabricated or invalid arguments. Only use available tools."
    )

    def build_system_prompt(self, tools: Optional[List[ToolSchema]] = None) -> str:
        """Build base system prompt including tool definitions."""
        parts = [self.SYSTEM_INSTRUCTIONS, self.ACTION_INSTRUCTIONS]

        if tools:
            tool_descriptions = []
            for t in tools:
                props = []
                param_items = t.parameters.items() if isinstance(t.parameters, dict) else [(p.name, p) for p in t.parameters]
                for p_name, p in param_items:
                    req_str = " (required)" if p.required else " (optional)"
                    p_type = p.type.value if hasattr(p.type, "value") else str(p.type)
                    props.append(f"    - {p_name} [{p_type}]{req_str}: {p.description}")
                props_str = "\n".join(props) if props else "    (No parameters required)"
                tool_descriptions.append(f"• Tool `{t.name}`: {t.description}\n{props_str}")

            parts.append("AVAILABLE TOOLS:\n" + "\n\n".join(tool_descriptions))

        return "\n\n".join(parts)

    def build_context_messages(
        self,
        state: AgentState,
        conversation_history: Optional[List[Message]] = None,
        tools: Optional[List[ToolSchema]] = None,
    ) -> List[Message]:
        """Construct complete message history for the ActionSelector."""
        messages: List[Message] = []

        # 1. System Prompt
        system_content = self.build_system_prompt(tools)
        messages.append(Message(role=Role.SYSTEM, content=system_content))

        # 2. Prior Conversation Context (if any, excluding user goal which is passed explicitly)
        if conversation_history:
            for msg in conversation_history[:-1]:
                if msg.role in (Role.USER, Role.ASSISTANT, "user", "assistant"):
                    messages.append(msg)

        # 3. User Goal
        messages.append(Message(role=Role.USER, content=state.user_goal))

        # 4. Current State & Plan Context Summary
        context_parts = [f"TASK CONTEXT:\n- Task ID: {state.task_id}\n- Current Iteration: {state.iteration}/{state.max_iterations}"]

        if state.current_plan:
            plan_lines = [f"CURRENT PLAN (Goal: {state.current_plan.goal}):"]
            for s in state.current_plan.steps:
                status_icon = "✓" if s.status == "completed" else ("●" if s.status == "in_progress" else ("✗" if s.status == "failed" else "○"))
                plan_lines.append(f"  {status_icon} Step {s.id}: {s.description} [{s.status}]")
            context_parts.append("\n".join(plan_lines))

        # 5. Observations / Step History
        if state.observations:
            obs_lines = ["PREVIOUS OBSERVATIONS:"]
            for o in state.observations:
                res = f"output: {json.dumps(o.output)}" if o.success else f"error: {o.error}"
                obs_lines.append(f"  - Step {o.step_number} [{o.type.value}] Tool: {o.tool_name or 'N/A'} -> {res}")
            context_parts.append("\n".join(obs_lines))

        messages.append(Message(role=Role.SYSTEM, content="\n\n".join(context_parts)))
        return messages
