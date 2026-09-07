"""Pydantic schemas for Phase 16 Skills API."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class SkillPermissionsSchema(BaseModel):
    allowed_tools: List[str] = []
    denied_tools: List[str] = []
    allowed_agents: List[str] = []
    denied_agents: List[str] = []
    max_model_calls: int = 50
    max_tool_calls: int = 30


class SkillCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=2000)
    category: str = "general"
    version: str = "1.0.0"
    configuration: Dict[str, Any] = {}
    required_tools: List[str] = []
    required_agents: List[str] = []
    workflow_id: Optional[str] = None
    permissions: SkillPermissionsSchema = SkillPermissionsSchema()
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    max_depth: int = 3
    max_retries: int = 3
    timeout_seconds: float = 300.0


class SkillUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    category: Optional[str] = None
    version: Optional[str] = None
    configuration: Optional[Dict[str, Any]] = None
    required_tools: Optional[List[str]] = None
    required_agents: Optional[List[str]] = None
    workflow_id: Optional[str] = None
    permissions: Optional[SkillPermissionsSchema] = None
    input_schema: Optional[Dict[str, Any]] = None
    output_schema: Optional[Dict[str, Any]] = None
    max_depth: Optional[int] = None
    max_retries: Optional[int] = None
    timeout_seconds: Optional[float] = None


class SkillExecuteRequest(BaseModel):
    input: Dict[str, Any] = {}
    conversation_id: Optional[str] = None


class SkillResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    name: str
    slug: str
    description: str
    category: str
    version: str
    status: str
    owner: str
    configuration: Dict[str, Any] = {}
    required_tools: List[str] = []
    required_agents: List[str] = []
    workflow_id: Optional[str] = None
    permissions: Dict[str, Any] = {}
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    is_system: bool = False
    enabled: bool = True
    max_depth: int = 3
    max_retries: int = 3
    timeout_seconds: float = 300.0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SkillListResponse(BaseModel):
    items: List[SkillResponse]
    total: int


class SkillExecutionResponse(BaseModel):
    execution_id: str
    status: str
    skill_id: Optional[str] = None
    skill_name: Optional[str] = None
    skill_version: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    duration_ms: Optional[float] = None


class SkillDiscoveryResponse(BaseModel):
    skills: List[Dict[str, Any]]
    request: str
    best_match: Optional[Dict[str, Any]] = None
    confidence: Optional[float] = None


class SkillValidateResponse(BaseModel):
    valid: bool
    errors: List[Dict[str, Any]] = []
