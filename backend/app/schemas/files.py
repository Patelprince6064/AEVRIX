"""Pydantic schemas for File Upload, Inspection, Code Execution, and Artifacts."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class FileUploadResponse(BaseModel):
    """Response returned upon successful file upload."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    original_filename: str
    mime_type: str
    file_type: str
    size_bytes: int
    sha256: str
    status: str
    conversation_id: Optional[str] = None
    created_at: datetime


class FileMetadataResponse(BaseModel):
    """Structured file metadata response."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    mime_type: str
    file_type: str
    size_bytes: int
    sha256: str
    status: str
    meta_info: Dict[str, Any] = Field(default_factory=dict)
    conversation_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class FileListResponse(BaseModel):
    """List of uploaded files."""
    files: List[FileMetadataResponse]
    total_count: int
    total_bytes: int


class FilePreviewResponse(BaseModel):
    """Preview structure for tabular, structured, or text files."""
    id: str
    filename: str
    file_type: str
    preview_type: str  # 'table', 'text', 'json', 'pdf'
    data: Any
    total_rows: Optional[int] = None
    total_pages: Optional[int] = None
    columns: Optional[List[str]] = None


class CodeExecutionRequest(BaseModel):
    """Request payload to execute Python code in sandbox."""
    code: str
    file_ids: List[str] = Field(default_factory=list)
    timeout_seconds: Optional[float] = 30.0


class GeneratedFileResponse(BaseModel):
    """Metadata for an artifact created during code execution."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    mime_type: str
    size_bytes: int
    created_at: datetime


class CodeExecutionResponse(BaseModel):
    """Result of sandboxed Python code execution."""
    id: str
    success: bool
    status: str  # 'completed', 'failed', 'timeout', 'rejected'
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: float
    generated_files: List[GeneratedFileResponse] = Field(default_factory=list)
    error: Optional[Dict[str, Any]] = None
