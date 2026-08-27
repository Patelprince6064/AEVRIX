from typing import Any, Dict, List

AGENT_CONFIGS: Dict[str, Dict[str, Any]] = {
    "GeneralAgent": {
        "capabilities": ["general"],
        "tools": [
            "calculator", "current_time", "text_stats", "web_search",
            "open_url", "file_read", "file_list", "memory_search", "python_analyze",
        ],
    },
    "ResearchAgent": {
        "capabilities": ["web_research", "source_analysis", "citations"],
        "tools": [
            "web_search", "open_url", "extract_page", "browser_open",
            "browser_read", "browser_scroll", "browser_back", "browser_click",
            "file_read", "memory_search",
        ],
    },
    "CodingAgent": {
        "capabilities": ["code_generation", "code_debugging"],
        "tools": [
            "python_execute", "python_analyze", "file_read",
            "file_list", "file_search", "calculator",
        ],
    },
    "DataAnalysisAgent": {
        "capabilities": ["data_analysis", "csv_analysis", "statistics", "visualization"],
        "tools": [
            "python_execute", "python_analyze", "file_read",
            "file_list", "file_search", "calculator",
        ],
    },
    "FileAgent": {
        "capabilities": ["file_management", "document_generation"],
        "tools": [
            "file_list", "file_info", "file_read", "file_search",
            "file_delete", "python_execute", "python_analyze",
        ],
    },
    "BrowserAgent": {
        "capabilities": ["browser_automation"],
        "tools": [
            "browser_open", "browser_read", "browser_scroll",
            "browser_back", "browser_click", "open_url",
            "extract_page", "web_search",
        ],
    },
    "WritingAgent": {
        "capabilities": ["writing"],
        "tools": ["file_read", "file_list", "memory_search", "python_analyze"],
    },
    "PlanningAgent": {
        "capabilities": ["planning"],
        "tools": ["file_read", "memory_search", "calculator"],
    },
    "VerificationAgent": {
        "capabilities": ["verification"],
        "tools": ["file_read", "python_analyze", "calculator", "memory_search"],
    },
}
