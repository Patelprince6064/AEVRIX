"""Pydantic schemas for Phase 19 Artifact API."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ArtifactGenerateRequest(BaseModel):
    """Request to generate an artifact."""
    format: str = Field(..., description="Output format: pdf, docx, xlsx, pptx")
    title: str = Field(..., min_length=1, max_length=500)
    subtitle: Optional[str] = None
    author: Optional[str] = None
    content: Optional[str] = None
    sections: Optional[List[Dict[str, Any]]] = None
    tables: Optional[List[List[List[str]]]] = None
    sources: Optional[List[Dict[str, Any]]] = None
    template_id: Optional[str] = None
    options: Optional[Dict[str, Any]] = None
    filename: Optional[str] = None
    expires_in_hours: Optional[int] = None


class ArtifactSectionSchema(BaseModel):
    title: str = ""
    content: str = ""
    level: int = 1
    tables: Optional[List[List[List[str]]]] = None
    lists: Optional[List[List[str]]] = None
    list_type: str = "bullet"


class ArtifactResponse(BaseModel):
    """Response for an artifact."""
    id: str
    user_id: str
    filename: str
    format: str
    mime_type: str
    size_bytes: int
    status: str
    title: str
    description: str
    source: str
    sources: List[Dict[str, Any]] = []
    checksum: str
    page_count: Optional[int] = None
    sheet_count: Optional[int] = None
    slide_count: Optional[int] = None
    metadata_json: Dict[str, Any] = {}
    created_at: str
    updated_at: str
    expires_at: Optional[str] = None


class ArtifactListResponse(BaseModel):
    """List of artifacts."""
    items: List[ArtifactResponse]
    total: int


class ArtifactValidationResponse(BaseModel):
    """Validation result for an artifact."""
    valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    format: str = ""
    page_count: Optional[int] = None
    sheet_count: Optional[int] = None
    slide_count: Optional[int] = None


class ArtifactVerificationResponse(BaseModel):
    """Verification result for an artifact."""
    verified: bool
    quality_score: float
    checks: List[Dict[str, Any]] = []
    issues: List[str] = []


class ArtifactGenerateResponse(BaseModel):
    """Response after generating an artifact."""
    artifact: ArtifactResponse
    validation: Optional[ArtifactValidationResponse] = None
    verification: Optional[ArtifactVerificationResponse] = None
    message: str = ""


class TemplateResponse(BaseModel):
    """Response for a document template."""
    id: str
    name: str
    description: str
    format: str
    sections: List[Dict[str, Any]]
    default_options: Dict[str, Any] = {}
