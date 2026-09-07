"""Pre-built workflow templates using existing AEVRIX agents and tools."""
import uuid
from typing import Dict, List, Optional, Any

from backend.app.workflows.definition import (
    WorkflowDefinition, WorkflowStep, StepType, TriggerConfig,
    TriggerType, WorkflowPermissions, RetryPolicy, FailurePolicy,
)


def _make_step(step_id: str, **kwargs) -> WorkflowStep:
    defaults = {
        "step_id": step_id,
        "step_type": StepType.AGENT,
        "agent_type": "general",
        "task_description": "",
        "dependencies": [],
        "failure_policy": FailurePolicy.STOP,
    }
    defaults.update(kwargs)
    return WorkflowStep(**defaults)


class WorkflowTemplates:
    """Registry of reusable workflow templates."""

    TEMPLATES: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def register(cls, template_id: str, name: str, description: str, definition_fn) -> None:
        cls.TEMPLATES[template_id] = {
            "id": template_id,
            "name": name,
            "description": description,
            "create": definition_fn,
        }

    @classmethod
    def get(cls, template_id: str) -> Optional[Dict[str, Any]]:
        return cls.TEMPLATES.get(template_id)

    @classmethod
    def list_templates(cls) -> List[Dict[str, str]]:
        return [
            {"id": tid, "name": t["name"], "description": t["description"]}
            for tid, t in cls.TEMPLATES.items()
        ]

    @classmethod
    def create_from_template(
        cls, template_id: str, user_id: str, overrides: Optional[Dict[str, Any]] = None
    ) -> Optional[WorkflowDefinition]:
        template = cls.TEMPLATES.get(template_id)
        if not template:
            return None
        definition = template["create"](user_id=user_id, overrides=overrides or {})
        return definition


def _create_research_workflow(user_id: str, overrides: Dict[str, Any]) -> WorkflowDefinition:
    topic = overrides.get("topic", "{{input.topic}}")

    steps = [
        _make_step(
            "research",
            step_type=StepType.AGENT,
            agent_type="research",
            task_description=f"Research the topic: {topic}",
            input_mapping={"topic": "{{input.topic}}"},
            output_mapping={"findings": "{{step.research.result}}", "sources": "{{step.research.sources}}"},
            retry_policy=RetryPolicy(max_retries=2, retry_delay=2.0),
            timeout_seconds=120.0,
        ),
        _make_step(
            "analyze",
            step_type=StepType.AGENT,
            agent_type="data_analysis",
            task_description="Analyze the research findings and extract key insights",
            dependencies=["research"],
            input_mapping={"research": "{{step.research.result}}"},
            output_mapping={"analysis": "{{step.analyze.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=90.0,
        ),
        _make_step(
            "verify",
            step_type=StepType.VERIFY,
            agent_type="verification",
            task_description="Verify the accuracy and completeness of the analysis",
            dependencies=["analyze"],
            input_mapping={
                "research": "{{step.research.result}}",
                "analysis": "{{step.analyze.result}}",
            },
            output_mapping={"verification": "{{step.verify.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=60.0,
        ),
        _make_step(
            "report",
            step_type=StepType.OUTPUT,
            task_description="Generate final research report",
            dependencies=["verify"],
            input_mapping={
                "research": "{{step.research.result}}",
                "analysis": "{{step.analyze.result}}",
                "verification": "{{step.verify.result}}",
            },
            output_config={"format": "report"},
            timeout_seconds=30.0,
        ),
    ]

    return WorkflowDefinition(
        id=str(uuid.uuid4()),
        name=overrides.get("name", "AI Research Workflow"),
        description=overrides.get("description", "Research a topic, analyze findings, verify, and generate report"),
        user_id=user_id,
        trigger=TriggerConfig(type=TriggerType.MANUAL),
        steps=steps,
        permissions=WorkflowPermissions(
            allowed_tools=["web_search", "file_read"],
            denied_tools=["file_delete", "external_publish"],
            max_model_calls=30,
            max_tool_calls=20,
        ),
        max_retries=2,
        timeout_seconds=600.0,
    )


def _create_coding_workflow(user_id: str, overrides: Dict[str, Any]) -> WorkflowDefinition:
    requirement = overrides.get("requirement", "{{input.requirement}}")

    steps = [
        _make_step(
            "plan",
            step_type=StepType.AGENT,
            agent_type="planning",
            task_description=f"Plan the implementation for: {requirement}",
            input_mapping={"requirement": "{{input.requirement}}"},
            output_mapping={"plan": "{{step.plan.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=60.0,
        ),
        _make_step(
            "generate_code",
            step_type=StepType.AGENT,
            agent_type="coding",
            task_description="Generate code based on the plan",
            dependencies=["plan"],
            input_mapping={"plan": "{{step.plan.result}}"},
            output_mapping={"code": "{{step.generate_code.result}}"},
            retry_policy=RetryPolicy(max_retries=2),
            timeout_seconds=120.0,
        ),
        _make_step(
            "execute_code",
            step_type=StepType.TOOL,
            tool_name="python_execute",
            task_description="Execute the generated code",
            dependencies=["generate_code"],
            input_mapping={"code": "{{step.generate_code.result}}"},
            output_mapping={"output": "{{step.execute_code.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=60.0,
        ),
        _make_step(
            "verify",
            step_type=StepType.VERIFY,
            agent_type="verification",
            task_description="Verify the code output and check for errors",
            dependencies=["execute_code"],
            input_mapping={
                "code": "{{step.generate_code.result}}",
                "output": "{{step.execute_code.result}}",
            },
            output_mapping={"verification": "{{step.verify.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=60.0,
        ),
    ]

    return WorkflowDefinition(
        id=str(uuid.uuid4()),
        name=overrides.get("name", "Code Development Workflow"),
        description=overrides.get("description", "Plan, generate, execute, and verify code"),
        user_id=user_id,
        trigger=TriggerConfig(type=TriggerType.MANUAL),
        steps=steps,
        permissions=WorkflowPermissions(
            allowed_tools=["web_search", "file_read", "python_execute"],
            denied_tools=["file_delete", "external_publish"],
            max_model_calls=20,
            max_tool_calls=15,
        ),
        max_retries=2,
        timeout_seconds=600.0,
    )


def _create_document_analysis_workflow(user_id: str, overrides: Dict[str, Any]) -> WorkflowDefinition:
    query = overrides.get("query", "{{input.query}}")

    steps = [
        _make_step(
            "retrieve",
            step_type=StepType.AGENT,
            agent_type="document",
            task_description=f"Retrieve relevant document chunks for: {query}",
            input_mapping={"query": "{{input.query}}"},
            output_mapping={"chunks": "{{step.retrieve.result}}", "sources": "{{step.retrieve.sources}}"},
            retry_policy=RetryPolicy(max_retries=2),
            timeout_seconds=60.0,
        ),
        _make_step(
            "analyze",
            step_type=StepType.AGENT,
            agent_type="general",
            task_description="Analyze the retrieved document chunks",
            dependencies=["retrieve"],
            input_mapping={"chunks": "{{step.retrieve.result}}"},
            output_mapping={"analysis": "{{step.analyze.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=90.0,
        ),
        _make_step(
            "verify",
            step_type=StepType.VERIFY,
            agent_type="verification",
            task_description="Verify findings against document sources",
            dependencies=["analyze"],
            input_mapping={
                "chunks": "{{step.retrieve.result}}",
                "analysis": "{{step.analyze.result}}",
            },
            output_mapping={"verification": "{{step.verify.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=60.0,
        ),
        _make_step(
            "respond",
            step_type=StepType.OUTPUT,
            task_description="Generate source-backed response",
            dependencies=["verify"],
            input_mapping={
                "analysis": "{{step.analyze.result}}",
                "verification": "{{step.verify.result}}",
                "sources": "{{step.retrieve.sources}}",
            },
            output_config={"format": "response"},
            timeout_seconds=30.0,
        ),
    ]

    return WorkflowDefinition(
        id=str(uuid.uuid4()),
        name=overrides.get("name", "Document Analysis Workflow"),
        description=overrides.get("description", "Retrieve, analyze, verify, and respond from documents"),
        user_id=user_id,
        trigger=TriggerConfig(type=TriggerType.MANUAL),
        steps=steps,
        permissions=WorkflowPermissions(
            allowed_tools=["file_read"],
            denied_tools=["file_delete", "external_publish"],
            max_model_calls=20,
            max_tool_calls=10,
        ),
        max_retries=2,
        timeout_seconds=600.0,
    )


def _create_multi_agent_workflow(user_id: str, overrides: Dict[str, Any]) -> WorkflowDefinition:
    steps = [
        _make_step(
            "research",
            step_type=StepType.AGENT,
            agent_type="research",
            task_description="Research the topic comprehensively",
            input_mapping={"topic": "{{input.topic}}"},
            output_mapping={"findings": "{{step.research.result}}", "sources": "{{step.research.sources}}"},
            retry_policy=RetryPolicy(max_retries=2),
            timeout_seconds=120.0,
        ),
        _make_step(
            "documents",
            step_type=StepType.AGENT,
            agent_type="document",
            task_description="Search documents for related content",
            input_mapping={"query": "{{input.topic}}"},
            output_mapping={"doc_findings": "{{step.documents.result}}", "doc_sources": "{{step.documents.sources}}"},
            retry_policy=RetryPolicy(max_retries=2),
            timeout_seconds=90.0,
        ),
        _make_step(
            "combine",
            step_type=StepType.TRANSFORM,
            task_description="Combine research and document findings",
            dependencies=["research", "documents"],
            transform_config={
                "type": "merge",
                "sources": ["research_result", "document_result"],
            },
            input_mapping={
                "research_result": "{{step.research.result}}",
                "document_result": "{{step.documents.result}}",
            },
            output_mapping={"combined": "{{step.combine.result}}"},
        ),
        _make_step(
            "code",
            step_type=StepType.AGENT,
            agent_type="coding",
            task_description="Generate code solution based on combined research",
            dependencies=["combine"],
            input_mapping={"combined": "{{step.combine.result}}"},
            output_mapping={"code": "{{step.code.result}}"},
            retry_policy=RetryPolicy(max_retries=2),
            timeout_seconds=120.0,
        ),
        _make_step(
            "test",
            step_type=StepType.TOOL,
            tool_name="python_execute",
            task_description="Execute and test the generated code",
            dependencies=["code"],
            input_mapping={"code": "{{step.code.result}}"},
            output_mapping={"test_output": "{{step.test.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=60.0,
        ),
        _make_step(
            "verify",
            step_type=StepType.VERIFY,
            agent_type="verification",
            task_description="Verify all results across agents",
            dependencies=["combine", "code", "test"],
            input_mapping={
                "combined": "{{step.combine.result}}",
                "code": "{{step.code.result}}",
                "test": "{{step.test.result}}",
            },
            output_mapping={"verification": "{{step.verify.result}}"},
            retry_policy=RetryPolicy(max_retries=1),
            timeout_seconds=60.0,
        ),
        _make_step(
            "output",
            step_type=StepType.OUTPUT,
            task_description="Synthesize final output from all agents",
            dependencies=["verify"],
            input_mapping={
                "research": "{{step.research.result}}",
                "documents": "{{step.documents.result}}",
                "code": "{{step.code.result}}",
                "verification": "{{step.verify.result}}",
            },
            output_config={"format": "synthesis"},
            timeout_seconds=30.0,
        ),
    ]

    return WorkflowDefinition(
        id=str(uuid.uuid4()),
        name=overrides.get("name", "Multi-Agent Research + Code Workflow"),
        description=overrides.get("description", "Research, document analysis, code generation, verification, and synthesis"),
        user_id=user_id,
        trigger=TriggerConfig(type=TriggerType.MANUAL),
        steps=steps,
        permissions=WorkflowPermissions(
            allowed_tools=["web_search", "file_read", "python_execute"],
            denied_tools=["file_delete", "external_publish"],
            max_model_calls=40,
            max_tool_calls=25,
            max_parallel_steps=3,
        ),
        max_retries=2,
        timeout_seconds=900.0,
    )


WorkflowTemplates.register("ai_research", "AI Research Workflow", "Research, analyze, verify, and report", _create_research_workflow)
WorkflowTemplates.register("code_development", "Code Development Workflow", "Plan, generate, execute, and verify code", _create_coding_workflow)
WorkflowTemplates.register("document_analysis", "Document Analysis Workflow", "Retrieve, analyze, verify documents", _create_document_analysis_workflow)
WorkflowTemplates.register("multi_agent", "Multi-Agent Research + Code", "Research + documents + code + verification", _create_multi_agent_workflow)
