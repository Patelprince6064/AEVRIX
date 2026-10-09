"""Built-in tools factory for AEVRIX Agent."""
from agent.tools.builtin.calculator import CalculatorTool
from agent.tools.builtin.current_time import CurrentTimeTool
from agent.tools.builtin.text_tools import TextStatsTool
from agent.tools.registry import ToolRegistry
from agent.tools.web.browser import (
    BrowserBackTool,
    BrowserClickTool,
    BrowserOpenTool,
    BrowserReadTool,
    BrowserScrollTool,
)
from agent.tools.web.browser_use_task import BrowserUseTaskTool
from agent.tools.web.extract import ExtractPageTool
from agent.tools.web.open_url import OpenURLTool
from agent.tools.web.search import WebSearchTool
from agent.tools.web.web_research import WebResearchTool


from agent.tools.files import (
    FileDeleteTool,
    FileInfoTool,
    FileListTool,
    FileReadTool,
    FileSearchTool,
)
from agent.tools.memory import (
    MemoryCreateTool,
    MemoryDeleteTool,
    MemoryListTool,
    MemorySearchTool,
    MemoryUpdateTool,
)
from agent.tools.documents import DocumentSearchTool
from agent.tools.python import PythonAnalyzeTool, PythonExecuteTool
from agent.tools.artifacts.generate_document import GenerateDocumentTool


def create_default_tool_registry() -> ToolRegistry:
    """Instantiate and register all standard Phase 2, 3, 4, 5, 6, and 13 tools."""
    registry = ToolRegistry()
    # Phase 2 computation & utilities
    registry.register(CalculatorTool())
    registry.register(CurrentTimeTool())
    registry.register(TextStatsTool())

    # Phase 4 Web & Browser tools
    registry.register(WebSearchTool())
    registry.register(OpenURLTool())
    registry.register(ExtractPageTool())
    registry.register(BrowserOpenTool())
    registry.register(BrowserReadTool())
    registry.register(BrowserScrollTool())
    registry.register(BrowserBackTool())
    registry.register(BrowserClickTool())
    registry.register(BrowserUseTaskTool())
    registry.register(WebResearchTool())


    # Phase 5 Files, Documents, & Sandboxed Python tools
    registry.register(FileListTool())
    registry.register(FileInfoTool())
    registry.register(FileReadTool())
    registry.register(FileSearchTool())
    registry.register(FileDeleteTool())
    registry.register(PythonAnalyzeTool())
    registry.register(PythonExecuteTool())

    # Phase 6 Memory & Knowledge tools
    registry.register(MemorySearchTool())
    registry.register(MemoryCreateTool())
    registry.register(MemoryUpdateTool())
    registry.register(MemoryDeleteTool())
    registry.register(MemoryListTool())

    # Phase 13 Document RAG tools
    registry.register(DocumentSearchTool())

    # Phase 19 Document Generation tools
    registry.register(GenerateDocumentTool())

    return registry


__all__ = [
    "CalculatorTool",
    "CurrentTimeTool",
    "TextStatsTool",
    "WebSearchTool",
    "OpenURLTool",
    "ExtractPageTool",
    "BrowserOpenTool",
    "BrowserReadTool",
    "BrowserScrollTool",
    "BrowserBackTool",
    "BrowserClickTool",
    "BrowserUseTaskTool",
    "WebResearchTool",
    "FileListTool",
    "FileInfoTool",
    "FileReadTool",
    "FileSearchTool",
    "FileDeleteTool",
    "PythonAnalyzeTool",
    "PythonExecuteTool",
    "MemorySearchTool",
    "MemoryCreateTool",
    "MemoryUpdateTool",
    "MemoryDeleteTool",
    "MemoryListTool",
    "GenerateDocumentTool",
    "create_default_tool_registry",
]


