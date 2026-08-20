"""Built-in tools factory for NOVA Agent."""
from agent.tools.builtin.calculator import CalculatorTool
from agent.tools.builtin.current_time import CurrentTimeTool
from agent.tools.builtin.text_tools import TextStatsTool
from agent.tools.registry import ToolRegistry


def create_default_tool_registry() -> ToolRegistry:
    """Instantiate and register all standard Phase 2 built-in tools."""
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    registry.register(CurrentTimeTool())
    registry.register(TextStatsTool())
    return registry


__all__ = [
    "CalculatorTool",
    "CurrentTimeTool",
    "TextStatsTool",
    "create_default_tool_registry",
]
