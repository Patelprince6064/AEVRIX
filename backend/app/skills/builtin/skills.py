"""Built-in system skill definitions for AEVRIX Phase 16."""
from backend.app.skills.definition import (
    SkillDefinition, SkillCategory, SkillStatus, SkillOwner, SkillPermissions
)


def get_builtin_skills() -> list[SkillDefinition]:
    """Return all built-in system skills."""
    return [
        _deep_research_skill(),
        _software_development_skill(),
        _document_analysis_skill(),
        _data_analysis_skill(),
        _code_debugging_skill(),
        _verification_skill(),
        _content_writing_skill(),
        _browser_interaction_skill(),
        _document_generation_skill(),
    ]


def register_builtin_skills():
    """Return registration data for built-in skills (used by registry on startup)."""
    return get_builtin_skills()


def _deep_research_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-deep-research",
        name="Deep Research",
        slug="deep-research",
        description="Performs comprehensive multi-source research with verification. Gathers information from web sources, analyzes findings, verifies claims, and produces a structured report.",
        category=SkillCategory.RESEARCH,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=["web_search", "open_url", "extract_page"],
        required_agents=["research", "verification"],
        permissions=SkillPermissions(
            allowed_tools=["web_search", "open_url", "extract_page"],
            denied_tools=["file_delete", "python_execute"],
            allowed_agents=["research", "verification", "writing"],
            max_model_calls=30,
            max_tool_calls=20,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Research topic"},
                "depth": {"type": "string", "enum": ["basic", "deep"], "default": "deep"},
                "require_verification": {"type": "boolean", "default": True},
            },
            "required": ["topic"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "findings": {"type": "array"},
                "sources": {"type": "array"},
                "verification": {"type": "object"},
            },
        },
        configuration={
            "workflow_steps": ["research", "analyze", "verify", "report"],
            "default_depth": "deep",
        },
        max_depth=3,
        max_retries=2,
        timeout_seconds=300.0,
    )


def _software_development_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-software-dev",
        name="Software Development",
        slug="software-development",
        description="Build, test, and verify software. Handles requirements analysis, code generation, execution, testing, debugging, and verification.",
        category=SkillCategory.CODING,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=["python_execute", "code_execution"],
        required_agents=["coding", "verification"],
        permissions=SkillPermissions(
            allowed_tools=["python_execute", "code_execution", "file_read", "file_write"],
            denied_tools=["file_delete", "external_publish"],
            allowed_agents=["coding", "verification", "planning"],
            max_model_calls=40,
            max_tool_calls=30,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "requirement": {"type": "string", "description": "Software requirement description"},
                "language": {"type": "string", "description": "Preferred programming language"},
                "test": {"type": "boolean", "default": True, "description": "Run tests after generation"},
            },
            "required": ["requirement"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "code": {"type": "string"},
                "tests": {"type": "string"},
                "verification": {"type": "object"},
            },
        },
        max_depth=4,
        max_retries=3,
        timeout_seconds=600.0,
    )


def _document_analysis_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-doc-analysis",
        name="Document Analysis",
        slug="document-analysis",
        description="Analyze uploaded documents using RAG. Retrieves relevant chunks, performs analysis, verifies findings, and provides source-backed answers.",
        category=SkillCategory.DOCUMENT,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=["document_search"],
        required_agents=["document", "verification"],
        permissions=SkillPermissions(
            allowed_tools=["document_search", "file_read"],
            denied_tools=["file_delete", "python_execute"],
            allowed_agents=["document", "verification"],
            max_model_calls=20,
            max_tool_calls=15,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "Question about the document"},
                "file_ids": {"type": "array", "description": "Specific file IDs to analyze"},
            },
            "required": ["question"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "answer": {"type": "string"},
                "sources": {"type": "array"},
                "chunks_used": {"type": "integer"},
            },
        },
        max_depth=3,
        max_retries=2,
        timeout_seconds=300.0,
    )


def _document_generation_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-document-generation",
        name="Document Generation",
        slug="document-generation",
        description="Generate professional documents in multiple formats: PDF, DOCX, XLSX, PPTX. Supports reports, presentations, spreadsheets, research documents, and more. Integrates with memory, RAG, web search, browser, and Python analysis to produce high-quality artifacts.",
        category=SkillCategory.DOCUMENT,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=[],
        required_agents=["writing", "verification"],
        permissions=SkillPermissions(
            allowed_tools=["web_search", "file_read", "file_write", "document_search", "python_execute"],
            denied_tools=["file_delete", "external_publish"],
            allowed_agents=["writing", "research", "verification", "document"],
            max_model_calls=25,
            max_tool_calls=15,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "format": {"type": "string", "enum": ["pdf", "docx", "xlsx", "pptx"], "description": "Output format"},
                "title": {"type": "string", "description": "Document title"},
                "content_description": {"type": "string", "description": "Description of what the document should contain"},
                "template_id": {"type": "string", "description": "Optional template to use"},
                "sections": {"type": "array", "description": "Specific sections to include"},
                "include_sources": {"type": "boolean", "default": True, "description": "Include source citations"},
                "research_first": {"type": "boolean", "default": False, "description": "Research the topic before generating"},
            },
            "required": ["format", "title"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "artifact_id": {"type": "string"},
                "filename": {"type": "string"},
                "format": {"type": "string"},
                "size_bytes": {"type": "integer"},
                "status": {"type": "string"},
            },
        },
        configuration={
            "supports_formats": ["pdf", "docx", "xlsx", "pptx"],
            "default_format": "pdf",
            "auto_research": True,
            "auto_verify": True,
        },
        max_depth=4,
        max_retries=3,
        timeout_seconds=300.0,
    )


def _data_analysis_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-data-analysis",
        name="Data Analysis",
        slug="data-analysis",
        description="Analyze CSV/XLSX data to identify trends, patterns, anomalies, and generate insights. Uses Python for data processing and visualization.",
        category=SkillCategory.DATA_ANALYSIS,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=["python_execute", "file_read"],
        required_agents=["data_analysis", "verification"],
        permissions=SkillPermissions(
            allowed_tools=["python_execute", "file_read"],
            denied_tools=["file_delete", "external_publish"],
            allowed_agents=["data_analysis", "verification"],
            max_model_calls=20,
            max_tool_calls=20,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "data_description": {"type": "string", "description": "Description of the data or analysis goal"},
                "file_ids": {"type": "array", "description": "Data file IDs to analyze"},
                "analysis_type": {"type": "string", "enum": ["overview", "trends", "anomalies", "correlations", "full"], "default": "full"},
            },
            "required": ["data_description"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "insights": {"type": "array"},
                "visualizations": {"type": "array"},
                "statistics": {"type": "object"},
            },
        },
        max_depth=3,
        max_retries=2,
        timeout_seconds=300.0,
    )


def _code_debugging_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-code-debugging",
        name="Code Debugging",
        slug="code-debugging",
        description="Debug and fix code issues. Analyzes errors, identifies root causes, generates fixes, executes/tests corrections, and verifies the solution.",
        category=SkillCategory.CODING,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=["python_execute", "code_execution"],
        required_agents=["coding", "verification"],
        permissions=SkillPermissions(
            allowed_tools=["python_execute", "code_execution", "file_read"],
            denied_tools=["file_delete"],
            allowed_agents=["coding", "verification"],
            max_model_calls=25,
            max_tool_calls=15,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Code with the bug"},
                "error_message": {"type": "string", "description": "Error message or description of the issue"},
                "language": {"type": "string", "description": "Programming language"},
            },
            "required": ["code"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "fixed_code": {"type": "string"},
                "explanation": {"type": "string"},
                "test_results": {"type": "object"},
            },
        },
        max_depth=3,
        max_retries=3,
        timeout_seconds=180.0,
    )


def _verification_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-verification",
        name="Verification",
        slug="verification",
        description="Verify AI outputs, claims, calculations, and results. Performs fact-checking, logical validation, source verification, and cross-referencing.",
        category=SkillCategory.VERIFICATION,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=["web_search"],
        required_agents=["verification"],
        permissions=SkillPermissions(
            allowed_tools=["web_search", "open_url"],
            denied_tools=["file_delete", "python_execute"],
            allowed_agents=["verification", "research"],
            max_model_calls=15,
            max_tool_calls=10,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "claim": {"type": "string", "description": "Claim or output to verify"},
                "context": {"type": "string", "description": "Additional context"},
                "verification_level": {"type": "string", "enum": ["basic", "thorough", "exhaustive"], "default": "thorough"},
            },
            "required": ["claim"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "verified": {"type": "boolean"},
                "confidence": {"type": "number"},
                "findings": {"type": "array"},
                "sources": {"type": "array"},
            },
        },
        max_depth=2,
        max_retries=2,
        timeout_seconds=120.0,
    )


def _content_writing_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-content-writing",
        name="Content Writing",
        slug="content-writing",
        description="Create high-quality written content including articles, reports, emails, documentation, and marketing copy. Supports research-backed writing.",
        category=SkillCategory.WRITING,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=[],
        required_agents=["writing", "verification"],
        permissions=SkillPermissions(
            allowed_tools=["web_search", "file_read", "file_write"],
            denied_tools=["file_delete", "python_execute"],
            allowed_agents=["writing", "verification", "research"],
            max_model_calls=20,
            max_tool_calls=10,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Content topic"},
                "content_type": {"type": "string", "enum": ["article", "report", "email", "documentation", "blog", "general"], "default": "general"},
                "tone": {"type": "string", "enum": ["formal", "casual", "technical", "persuasive", "neutral"], "default": "neutral"},
                "length": {"type": "string", "enum": ["short", "medium", "long"], "default": "medium"},
                "research_first": {"type": "boolean", "default": False},
            },
            "required": ["topic"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "content": {"type": "string"},
                "word_count": {"type": "integer"},
                "sources_used": {"type": "array"},
            },
        },
        max_depth=3,
        max_retries=2,
        timeout_seconds=240.0,
    )


def _browser_interaction_skill() -> SkillDefinition:
    return SkillDefinition(
        id="sys-browser-interaction",
        name="Browser Interaction",
        slug="browser-interaction",
        description="Controlled browser interaction for navigating websites, clicking elements, typing into forms, extracting information, taking screenshots, and downloading files. All sensitive actions require user approval.",
        category=SkillCategory.BROWSER,
        version="1.0.0",
        status=SkillStatus.ACTIVE,
        owner=SkillOwner.SYSTEM,
        is_system=True,
        enabled=True,
        required_tools=["browser_navigate", "browser_click", "browser_type", "browser_extract"],
        required_agents=[],
        permissions=SkillPermissions(
            allowed_tools=["browser_navigate", "browser_click", "browser_type",
                           "browser_extract", "browser_screenshot", "browser_scroll"],
            denied_tools=["file_delete", "python_execute"],
            allowed_agents=[],
            max_model_calls=15,
            max_tool_calls=30,
        ),
        input_schema={
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Target URL to open"},
                "goal": {"type": "string", "description": "What to accomplish on the website"},
                "actions": {"type": "array", "description": "Specific actions to perform"},
            },
            "required": ["goal"],
        },
        output_schema={
            "type": "object",
            "properties": {
                "result": {"type": "string"},
                "screenshots": {"type": "array"},
                "extracted_data": {"type": "object"},
                "url": {"type": "string"},
            },
        },
        configuration={
            "requires_browser": True,
            "max_actions": 30,
            "requires_approval_for": ["purchase", "payment", "send_message", "delete_data"],
        },
        max_depth=3,
        max_retries=2,
        timeout_seconds=300.0,
    )
