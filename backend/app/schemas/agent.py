"""Pydantic schemas for Agent Task, Step, Observation, and Execution APIs."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class AgentStepResponse(BaseModel):
    """Schema for an individual agent step."""
    id: str
    task_id: str
    step_number: int
    description: str
    tool_name: Optional[str] = None
    status: str
    action_type: Optional[str] = None
    action_arguments: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0

    model_config = ConfigDict(from_attributes=True)


class AgentObservationResponse(BaseModel):
    """Schema for an individual agent observation."""
    id: str
    task_id: str
    step_number: int
    observation_type: str
    tool_name: Optional[str] = None
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AgentTaskResponse(BaseModel):
    """Schema for complete Agent Task state and execution summary."""
    id: str
    conversation_id: str
    user_goal: str
    status: str
    plan: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0
    error: Optional[str] = None
    steps: List[AgentStepResponse] = Field(default_factory=list)
    observations: List[AgentObservationResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class AgentCancelResponse(BaseModel):
    """Schema for agent task cancellation result."""
    task_id: str
    success: bool
    message: str
