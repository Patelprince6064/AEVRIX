from typing import Dict, List, Optional, Any

from backend.app.workflows.definition import WorkflowDefinition, TriggerType, WorkflowStatus, WORKFLOW_TRANSITIONS
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class WorkflowValidator:
    """Validates workflow definitions and state transitions."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()

    def validate_definition(self, definition: WorkflowDefinition) -> List[str]:
        """Validate a workflow definition. Returns list of error messages (empty if valid)."""
        errors = []
        
        # Basic validation
        if not definition.name or not definition.name.strip():
            errors.append("Workflow name is required")
        
        if len(definition.name) > 200:
            errors.append("Workflow name must be 200 characters or less")
        
        if not definition.steps:
            errors.append("Workflow must have at least one step")
        
        if len(definition.steps) > self.settings.MAX_WORKFLOW_STEPS:
            errors.append(f"Workflow cannot have more than {self.settings.MAX_WORKFLOW_STEPS} steps")
        
        # Step validation
        step_ids = set()
        for step in definition.steps:
            if not step.step_id:
                errors.append("Each step must have a step_id")
            elif step.step_id in step_ids:
                errors.append(f"Duplicate step_id: {step.step_id}")
            else:
                step_ids.add(step.step_id)
            
            if not step.agent_type:
                errors.append(f"Step {step.step_id}: agent_type is required")
            
            if not step.task_description:
                errors.append(f"Step {step.step_id}: task_description is required")
            
            if step.timeout_seconds is not None and step.timeout_seconds <= 0:
                errors.append(f"Step {step.step_id}: timeout must be positive")
        
        # Trigger validation
        if definition.trigger.type == TriggerType.SCHEDULE:
            if definition.trigger.schedule_frequency is None:
                errors.append("Schedule trigger requires a frequency")
        
        if definition.trigger.type == TriggerType.CONDITION:
            if not definition.conditions:
                errors.append("Condition trigger requires at least one condition")
        
        # Condition validation
        for i, condition in enumerate(definition.conditions):
            if not condition.condition_type:
                errors.append(f"Condition {i}: condition_type is required")
            if condition.debounce_minutes < 0:
                errors.append(f"Condition {i}: debounce_minutes must be non-negative")
        
        # Permission validation
        if definition.permissions.max_model_calls <= 0:
            errors.append("max_model_calls must be positive")
        if definition.permissions.max_tool_calls <= 0:
            errors.append("max_tool_calls must be positive")
        
        # General validation
        if definition.max_retries < 0:
            errors.append("max_retries must be non-negative")
        
        if definition.timeout_seconds <= 0:
            errors.append("timeout_seconds must be positive")
        
        return errors

    def validate_transition(self, current_status: str, new_status: str) -> bool:
        """Check if a status transition is valid."""
        allowed = WORKFLOW_TRANSITIONS.get(current_status, [])
        return new_status in allowed

    def get_allowed_transitions(self, current_status: str) -> List[str]:
        """Get list of valid next statuses from current status."""
        return WORKFLOW_TRANSITIONS.get(current_status, [])

    def validate_workflow_for_activation(self, definition: WorkflowDefinition) -> List[str]:
        """Additional checks required before activation."""
        errors = self.validate_definition(definition)
        
        # Must have at least one notification method if side effects exist
        if definition.has_external_side_effects():
            if not definition.permissions.requires_approval_for:
                errors.append("Workflows with external side effects should define approval requirements")
        
        # Timeout should be reasonable
        if definition.timeout_seconds > self.settings.MAX_WORKFLOW_DURATION:
            errors.append(f"Workflow timeout ({definition.timeout_seconds}s) exceeds maximum ({self.settings.MAX_WORKFLOW_DURATION}s)")
        
        return errors
