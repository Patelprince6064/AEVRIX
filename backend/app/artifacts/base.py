"""Base abstractions for the Artifact Generation System."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class ArtifactFormat(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    PPTX = "pptx"


class ArtifactStatus(str, Enum):
    GENERATING = "generating"
    READY = "ready"
    FAILED = "failed"
    DELETED = "deleted"
    EXPIRED = "expired"


MIME_TYPES = {
    ArtifactFormat.PDF: "application/pdf",
    ArtifactFormat.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ArtifactFormat.XLSX: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ArtifactFormat.PPTX: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}

EXTENSIONS = {
    ArtifactFormat.PDF: ".pdf",
    ArtifactFormat.DOCX: ".docx",
    ArtifactFormat.XLSX: ".xlsx",
    ArtifactFormat.PPTX: ".pptx",
}


@dataclass
class ArtifactMetadata:
    """Metadata for a generated artifact."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    filename: str = ""
    format: ArtifactFormat = ArtifactFormat.PDF
    mime_type: str = ""
    size_bytes: int = 0
    status: ArtifactStatus = ArtifactStatus.GENERATING
    title: str = ""
    description: str = ""
    source: str = "manual"
    sources: List[Dict[str, Any]] = field(default_factory=list)
    checksum: str = ""
    page_count: Optional[int] = None
    sheet_count: Optional[int] = None
    slide_count: Optional[int] = None
    metadata_json: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    expires_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["format"] = self.format.value
        d["status"] = self.status.value
        d["created_at"] = self.created_at.isoformat()
        d["updated_at"] = self.updated_at.isoformat()
        if self.expires_at:
            d["expires_at"] = self.expires_at.isoformat()
        return d


@dataclass
class DocumentSection:
    """A section within a document to be generated."""
    title: str = ""
    content: str = ""
    level: int = 1
    sections: List["DocumentSection"] = field(default_factory=list)
    tables: List[List[List[str]]] = field(default_factory=list)
    lists: List[List[str]] = field(default_factory=list)
    list_type: str = "bullet"  # "bullet" or "numbered"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ArtifactContent:
    """Content specification for artifact generation."""
    title: str = ""
    subtitle: str = ""
    author: str = ""
    sections: List[DocumentSection] = field(default_factory=list)
    tables: List[List[List[str]]] = field(default_factory=list)
    headers: List[str] = field(default_factory=list)
    footer: str = ""
    sources: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    options: Dict[str, Any] = field(default_factory=dict)


class ArtifactGenerator(ABC):
    """Abstract base class for all artifact generators."""

    @property
    @abstractmethod
    def format(self) -> ArtifactFormat:
        """Return the artifact format this generator produces."""
        ...

    @abstractmethod
    async def generate(
        self,
        content: ArtifactContent,
        output_path: str,
        metadata: Optional[ArtifactMetadata] = None,
    ) -> ArtifactMetadata:
        """Generate an artifact file and return updated metadata."""
        ...

    @abstractmethod
    async def validate(self, file_path: str) -> Dict[str, Any]:
        """Validate the generated artifact. Returns validation result."""
        ...

    def get_metadata(self) -> Dict[str, Any]:
        """Return generator-specific metadata."""
        return {
            "format": self.format.value,
            "mime_type": MIME_TYPES.get(self.format, ""),
            "extension": EXTENSIONS.get(self.format, ""),
        }
