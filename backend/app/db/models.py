"""SQLAlchemy database models for AEVRIX Agent."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from backend.app.db.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


class Conversation(Base):
    """Conversation session model."""

    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(36), nullable=True, index=True)  # Owner user ID
    title = Column(String(255), nullable=False, default="New Conversation")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
        lazy="selectin",
    )
    tool_executions = relationship(
        "ToolExecution",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ToolExecution.started_at",
        lazy="selectin",
    )
    agent_tasks = relationship(
        "AgentTaskDB",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="AgentTaskDB.created_at",
        lazy="selectin",
    )
    summary = relationship(
        "ConversationSummaryDB",
        cascade="all, delete-orphan",
        uselist=False,
        lazy="selectin",
    )
    orchestrated_tasks = relationship(
        "OrchestratedTaskDB",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class Message(Base):
    """Chat message model."""

    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role = Column(String(50), nullable=False)  # 'user', 'assistant', 'system', 'tool'
    content = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    __table_args__ = (
        Index("idx_conv_created", "conversation_id", "created_at"),
    )


class ToolExecution(Base):
    """Auditing model for tool calls and execution results."""

    __tablename__ = "tool_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message_id = Column(String(36), nullable=True)
    tool_name = Column(String(100), nullable=False)
    arguments = Column(Text, nullable=False, default="{}")
    status = Column(String(50), nullable=False, default="completed")  # 'running', 'completed', 'failed'
    result = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    duration_ms = Column(Float, nullable=False, default=0.0)

    # Relationships
    conversation = relationship("Conversation", back_populates="tool_executions")

    __table_args__ = (
        Index("idx_tool_conv", "conversation_id", "started_at"),
    )


class AgentTaskDB(Base):
    """Persisted record of an autonomous agent task execution."""

    __tablename__ = "agent_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_goal = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="pending")  # 'pending', 'planning', 'executing', 'completed', 'failed', 'cancelled', 'max_iterations'
    plan = Column(Text, nullable=True)  # Serialized JSON Plan
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Float, nullable=False, default=0.0)
    error = Column(Text, nullable=True)

    # Relationships
    conversation = relationship("Conversation", back_populates="agent_tasks")
    steps = relationship(
        "AgentStepDB",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="AgentStepDB.step_number",
        lazy="selectin",
    )
    observations = relationship(
        "AgentObservationDB",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="AgentObservationDB.step_number",
        lazy="selectin",
    )
    web_sources = relationship(
        "WebSourceDB",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    citations = relationship(
        "CitationDB",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    code_executions = relationship(
        "CodeExecutionDB",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    generated_files = relationship(
        "GeneratedFileDB",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    evaluations = relationship(
        "EvaluationDB",
        back_populates="task",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    retry_attempts = relationship(
        "RetryAttemptDB",
        back_populates="task",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_task_conv", "conversation_id", "created_at"),
    )


class AgentStepDB(Base):
    """Persisted step in an agent plan or execution iteration."""

    __tablename__ = "agent_steps"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_number = Column(Integer, nullable=False)
    description = Column(Text, nullable=False)
    tool_name = Column(String(100), nullable=True)
    status = Column(String(50), nullable=False, default="pending")  # 'pending', 'in_progress', 'completed', 'failed', 'skipped'
    action_type = Column(String(50), nullable=True)
    action_arguments = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Float, nullable=False, default=0.0)

    # Relationships
    task = relationship("AgentTaskDB", back_populates="steps")

    __table_args__ = (
        Index("idx_step_task", "task_id", "step_number"),
    )


class AgentObservationDB(Base):
    """Persisted observation recorded during an agent execution step."""

    __tablename__ = "agent_observations"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_number = Column(Integer, nullable=False)
    observation_type = Column(String(50), nullable=False, default="tool_result")
    tool_name = Column(String(100), nullable=True)
    success = Column(Boolean, nullable=False, default=True)
    output = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    task = relationship("AgentTaskDB", back_populates="observations")

    __table_args__ = (
        Index("idx_obs_task", "task_id", "step_number"),
    )


class WebSourceDB(Base):
    """Persisted web source discovered or read during an agent task."""

    __tablename__ = "web_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    agent_task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    url = Column(Text, nullable=False)
    title = Column(String(500), nullable=False, default="")
    domain = Column(String(255), nullable=False, default="")
    source_type = Column(String(50), nullable=False, default="webpage")  # 'search_result', 'webpage', 'browser_page'
    retrieved_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    meta_info = Column(Text, nullable=True, default="{}")

    # Relationships
    pages = relationship(
        "WebPageDB",
        back_populates="source",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    citations = relationship(
        "CitationDB",
        back_populates="source",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_websrc_task", "agent_task_id", "retrieved_at"),
    )


class WebPageDB(Base):
    """Persisted clean webpage text and content hash."""

    __tablename__ = "web_pages"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    source_id = Column(
        String(36),
        ForeignKey("web_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    content_hash = Column(String(64), nullable=False, index=True)
    content = Column(Text, nullable=False, default="")
    retrieved_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    source = relationship("WebSourceDB", back_populates="pages")


class CitationDB(Base):
    """Persisted citation linking an agent task statement to a verified source."""

    __tablename__ = "citations"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    agent_task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_id = Column(
        String(36),
        ForeignKey("web_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message_id = Column(String(36), nullable=True)
    reference_label = Column(String(50), nullable=False, default="[1]")  # '[1]', '[2]'

    # Relationships
    source = relationship("WebSourceDB", back_populates="citations")

    __table_args__ = (
        Index("idx_citation_task", "agent_task_id", "source_id"),
    )


# ─── Phase 5: Files, Documents & Code Execution Models ───────────────────────

class FileDB(Base):
    """Persisted user uploaded file record."""

    __tablename__ = "files"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(100), nullable=True, default="default_user", index=True)
    project_id = Column(String(100), nullable=True, default="default_project")
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    mime_type = Column(String(100), nullable=False)
    file_type = Column(String(50), nullable=False)  # 'txt', 'csv', 'json', 'pdf', 'docx', 'xlsx', 'md'
    size_bytes = Column(Integer, nullable=False, default=0)
    sha256 = Column(String(64), nullable=False, index=True)
    storage_path = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="uploaded")  # 'uploaded', 'processing', 'ready', 'failed', 'deleted'
    meta_info = Column(Text, nullable=True, default="{}")  # Serialized metadata (row_count, page_count, columns, etc.)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    conversation = relationship("Conversation", backref="uploaded_files")
    jobs = relationship(
        "FileProcessingJobDB",
        back_populates="file",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_file_user_created", "user_id", "created_at"),
        Index("idx_file_conv", "conversation_id", "created_at"),
    )


class FileProcessingJobDB(Base):
    """Background document extraction/processing job audit."""

    __tablename__ = "file_processing_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    file_id = Column(
        String(36),
        ForeignKey("files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status = Column(String(50), nullable=False, default="pending")  # 'pending', 'processing', 'completed', 'failed'
    processor = Column(String(50), nullable=False, default="auto")
    extracted_chars = Column(Integer, nullable=False, default=0)
    error = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    file = relationship("FileDB", back_populates="jobs")


class CodeExecutionDB(Base):
    """Audit trail of sandboxed Python code execution."""

    __tablename__ = "code_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    agent_task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    status = Column(String(50), nullable=False, default="completed")  # 'completed', 'failed', 'timeout', 'rejected'
    code_hash = Column(String(64), nullable=False, index=True)
    code = Column(Text, nullable=False)
    exit_code = Column(Integer, nullable=False, default=0)
    stdout = Column(Text, nullable=True)
    stderr = Column(Text, nullable=True)
    duration_ms = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    generated_files = relationship(
        "GeneratedFileDB",
        back_populates="execution",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class GeneratedFileDB(Base):
    """Output artifacts created during sandboxed execution (e.g. Matplotlib charts, cleaned CSVs)."""

    __tablename__ = "generated_files"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    agent_task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    source_execution_id = Column(
        String(36),
        ForeignKey("code_executions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    filename = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False, default="application/octet-stream")
    size_bytes = Column(Integer, nullable=False, default=0)
    storage_path = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    execution = relationship("CodeExecutionDB", back_populates="generated_files")


# ─── Phase 6: Persistent Memory, Knowledge Retrieval & Personalization ────────

class MemoryDB(Base):
    """Persisted memory entry record."""

    __tablename__ = "memories"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(100), nullable=False, default="default_user", index=True)
    project_id = Column(String(100), nullable=True, index=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    memory_type = Column(String(50), nullable=False, default="semantic")  # 'working', 'episodic', 'semantic', 'preference', 'project', 'knowledge', 'procedural', 'conversational'
    content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    importance = Column(Float, nullable=False, default=0.5)
    confidence = Column(Float, nullable=False, default=0.8)
    importance_level = Column(String(20), nullable=False, default="medium")  # 'low', 'medium', 'high', 'critical'
    status = Column(String(50), nullable=False, default="active")  # 'active', 'archived', 'deleted', 'expired', 'superseded'
    version = Column(Integer, nullable=False, default=1)
    access_count = Column(Integer, nullable=False, default=0)
    meta_info = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    last_accessed_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    sources = relationship(
        "MemorySourceDB",
        back_populates="memory",
        cascade="all, delete-orphan",
        order_by="MemorySourceDB.created_at",
        lazy="selectin",
    )
    embedding = relationship(
        "MemoryEmbeddingDB",
        back_populates="memory",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_memory_user_status", "user_id", "status"),
        Index("idx_memory_user_type", "user_id", "memory_type"),
        Index("idx_memory_user_project", "user_id", "project_id"),
        Index("idx_memory_version", "id", "version"),
    )


class MemorySourceDB(Base):
    """Provenance tracking for where a memory originated."""

    __tablename__ = "memory_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    memory_id = Column(
        String(36),
        ForeignKey("memories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_type = Column(String(50), nullable=False, default="agent_generated")  # 'conversation', 'message', 'document', 'web_source', 'user_explicit', 'agent_generated'
    source_id = Column(String(100), nullable=True)
    source_text = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    memory = relationship("MemoryDB", back_populates="sources")


class MemoryEmbeddingDB(Base):
    """Vector embedding for a memory entry."""

    __tablename__ = "memory_embeddings"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    memory_id = Column(
        String(36),
        ForeignKey("memories.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    embedding = Column(Text, nullable=False)  # JSON-serialized list of floats
    model = Column(String(100), nullable=False, default="mock-embedding-v1")
    embedding_status = Column(String(50), nullable=False, default="ready")  # 'ready', 'pending', 'failed'
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    memory = relationship("MemoryDB", back_populates="embedding")


class DocumentChunkDB(Base):
    """Persisted chunk of an uploaded file or document for knowledge retrieval."""

    __tablename__ = "document_chunks"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    file_id = Column(
        String(36),
        ForeignKey("files.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    page_number = Column(Integer, nullable=True)
    chunk_index = Column(Integer, nullable=False, default=0)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    embedding = relationship(
        "DocumentEmbeddingDB",
        back_populates="chunk",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_chunk_file_index", "file_id", "chunk_index"),
    )


class DocumentEmbeddingDB(Base):
    """Vector embedding for a document chunk."""

    __tablename__ = "document_embeddings"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    chunk_id = Column(
        String(36),
        ForeignKey("document_chunks.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    embedding = Column(Text, nullable=False)  # JSON-serialized list of floats
    model = Column(String(100), nullable=False, default="mock-embedding-v1")
    embedding_status = Column(String(50), nullable=False, default="ready")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    chunk = relationship("DocumentChunkDB", back_populates="embedding")


class ConversationSummaryDB(Base):
    """Compressed conversation summary for long-term context reduction."""

    __tablename__ = "conversation_summaries"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    summary = Column(Text, nullable=False, default="")
    message_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class MemorySettingsDB(Base):
    """User-controlled memory configuration settings."""

    __tablename__ = "memory_settings"

    user_id = Column(String(100), primary_key=True, default="default_user")
    enabled = Column(Boolean, nullable=False, default=True)
    automatic_memory = Column(Boolean, nullable=False, default=True)
    min_importance = Column(Float, nullable=False, default=0.60)
    min_confidence = Column(Float, nullable=False, default=0.70)
    max_memories = Column(Integer, nullable=False, default=8)
    max_memory_tokens = Column(Integer, nullable=False, default=2000)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class MemoryAuditLogDB(Base):
    """Audit trail for memory operations - tracks all create/read/update/delete/forget actions."""

    __tablename__ = "memory_audit_log"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    memory_id = Column(String(36), nullable=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    action = Column(String(50), nullable=False)  # 'create', 'read', 'update', 'delete', 'forget', 'search', 'retrieve'
    source = Column(String(50), nullable=False, default="api")  # 'api', 'chat', 'skill', 'workflow', 'system'
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_memaudit_user_action", "user_id", "action"),
        Index("idx_memaudit_memory", "memory_id", "action"),
        Index("idx_memaudit_created", "created_at"),
    )


# ─── Phase 7: Self-Evaluation, Verification, Reflection & Quality Control ─────

class EvaluationDB(Base):
    """Persisted record of an agent task evaluation."""

    __tablename__ = "evaluations"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    agent_task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status = Column(String(50), nullable=False, default="pending")  # 'pass', 'fail', 'needs_revision', 'uncertain', 'blocked'
    quality_score = Column(Float, nullable=False, default=0.0)
    evaluation_type = Column(String(50), nullable=False, default="adaptive")  # 'low', 'medium', 'high', 'adaptive'
    dimension_scores = Column(Text, nullable=True, default="{}")  # JSON-serialized dict of dimension scores
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    task = relationship("AgentTaskDB", back_populates="evaluations")
    issues = relationship(
        "EvaluationIssueDB",
        back_populates="evaluation",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    verifications = relationship(
        "VerificationResultDB",
        back_populates="evaluation",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_eval_task_created", "agent_task_id", "created_at"),
    )


class EvaluationIssueDB(Base):
    """Persisted quality or verification issue found during self-evaluation."""

    __tablename__ = "evaluation_issues"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    evaluation_id = Column(
        String(36),
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    issue_type = Column(String(50), nullable=False)  # 'missing_requirement', 'unsupported_claim', 'tool_failure', 'contradiction', etc.
    severity = Column(String(50), nullable=False, default="medium")  # 'low', 'medium', 'high', 'critical'
    description = Column(Text, nullable=False)
    evidence_ref = Column(Text, nullable=True)  # Evidence ID or reference description
    resolved = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    evaluation = relationship("EvaluationDB", back_populates="issues")

    __table_args__ = (
        Index("idx_issue_eval", "evaluation_id", "severity"),
    )


class VerificationResultDB(Base):
    """Persisted claim-by-claim verification record."""

    __tablename__ = "verification_results"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    evaluation_id = Column(
        String(36),
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    claim = Column(Text, nullable=False)
    verification_state = Column(String(50), nullable=False, default="uncertain")  # 'verified', 'partially_verified', 'unsupported', 'contradicted', 'uncertain'
    evidence_id = Column(String(100), nullable=True)
    confidence = Column(Float, nullable=False, default=0.0)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    evaluation = relationship("EvaluationDB", back_populates="verifications")

    __table_args__ = (
        Index("idx_verif_eval", "evaluation_id", "verification_state"),
    )


class RetryAttemptDB(Base):
    """Audit log of automated agent recovery and reflection retries."""

    __tablename__ = "retry_attempts"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    agent_task_id = Column(
        String(36),
        ForeignKey("agent_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_number = Column(Integer, nullable=False)
    failure_type = Column(String(50), nullable=False)  # 'tool_error', 'verification_failure', 'validation_error', etc.
    recovery_action = Column(Text, nullable=False)
    result = Column(String(50), nullable=False, default="pending")  # 'succeeded', 'failed', 'partial'
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    task = relationship("AgentTaskDB", back_populates="retry_attempts")

    __table_args__ = (
        Index("idx_retry_task_attempt", "agent_task_id", "attempt_number"),
    )


# ─── Phase 8: Multi-Agent Orchestration Models ────────────────────────────────

class OrchestratedTaskDB(Base):
    """Root task record for a multi-agent orchestrated execution."""

    __tablename__ = "orchestrated_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    conversation_id = Column(
        String(36),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    user_id = Column(String(100), nullable=True, default="default_user", index=True)
    user_goal = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="pending")  # pending/planning/running/waiting/waiting_approval/completed/failed/cancelled
    priority = Column(String(20), nullable=False, default="normal")  # low/normal/high/urgent
    plan_json = Column(Text, nullable=True)   # JSON-serialized TaskGraph description
    result_json = Column(Text, nullable=True) # JSON aggregated final result
    error = Column(Text, nullable=True)
    delegation_depth = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    subtasks = relationship(
        "SubTaskDB",
        back_populates="orchestrated_task",
        cascade="all, delete-orphan",
        order_by="SubTaskDB.created_at",
        lazy="selectin",
    )
    approvals = relationship(
        "ApprovalDB",
        back_populates="orchestrated_task",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    job_runs = relationship(
        "JobRunDB",
        back_populates="orchestrated_task",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    usage = relationship(
        "TaskUsageDB",
        back_populates="orchestrated_task",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_orch_task_user", "user_id", "created_at"),
        Index("idx_orch_task_conv", "conversation_id", "created_at"),
        Index("idx_orch_task_status", "status", "created_at"),
    )


class SubTaskDB(Base):
    """Individual subtask within a multi-agent orchestrated execution."""

    __tablename__ = "subtasks"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    orchestrated_task_id = Column(
        String(36),
        ForeignKey("orchestrated_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_type = Column(String(100), nullable=False, default="general")  # agent type name
    task_description = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="pending")  # pending/queued/running/waiting/waiting_approval/completed/failed/cancelled/blocked/retrying
    priority = Column(String(20), nullable=False, default="normal")
    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)
    inputs_json = Column(Text, nullable=True, default="{}")   # JSON context provided to agent
    outputs_json = Column(Text, nullable=True, default="{}")  # JSON result from agent
    error = Column(Text, nullable=True)
    last_heartbeat = Column(DateTime(timezone=True), nullable=True)
    idempotency_key = Column(String(100), nullable=True, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    orchestrated_task = relationship("OrchestratedTaskDB", back_populates="subtasks")
    messages_sent = relationship(
        "AgentMessageDB",
        foreign_keys="AgentMessageDB.sender_subtask_id",
        back_populates="sender_subtask",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    messages_received = relationship(
        "AgentMessageDB",
        foreign_keys="AgentMessageDB.receiver_subtask_id",
        back_populates="receiver_subtask",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_subtask_orch", "orchestrated_task_id", "created_at"),
        Index("idx_subtask_status", "orchestrated_task_id", "status"),
    )


class TaskDependencyDB(Base):
    """Dependency edge between subtasks in the task graph."""

    __tablename__ = "task_dependencies"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    task_id = Column(
        String(36),
        ForeignKey("subtasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    depends_on_task_id = Column(
        String(36),
        ForeignKey("subtasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_dep_task", "task_id", "depends_on_task_id"),
    )


class AgentMessageDB(Base):
    """Structured agent-to-agent communication record."""

    __tablename__ = "agent_messages"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    orchestrated_task_id = Column(
        String(36),
        ForeignKey("orchestrated_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sender_subtask_id = Column(
        String(36),
        ForeignKey("subtasks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    receiver_subtask_id = Column(
        String(36),
        ForeignKey("subtasks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    message_type = Column(String(50), nullable=False)  # TASK_REQUEST/TASK_RESULT/TASK_ERROR/STATUS_UPDATE/APPROVAL_REQUEST/CANCELLATION/VERIFICATION_REQUEST
    payload_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    sender_subtask = relationship(
        "SubTaskDB",
        foreign_keys=[sender_subtask_id],
        back_populates="messages_sent",
    )
    receiver_subtask = relationship(
        "SubTaskDB",
        foreign_keys=[receiver_subtask_id],
        back_populates="messages_received",
    )

    __table_args__ = (
        Index("idx_msg_orch_task", "orchestrated_task_id", "created_at"),
    )


class ApprovalDB(Base):
    """Human approval request for a sensitive agent action."""

    __tablename__ = "approvals"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    orchestrated_task_id = Column(
        String(36),
        ForeignKey("orchestrated_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subtask_id = Column(
        String(36),
        ForeignKey("subtasks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    agent_type = Column(String(100), nullable=True)
    action = Column(Text, nullable=False)         # Specific action description (narrow scope)
    reason = Column(Text, nullable=True)          # Why approval is required
    risk_level = Column(String(20), nullable=False, default="medium")  # low/medium/high/critical
    status = Column(String(20), nullable=False, default="pending")     # pending/approved/rejected/expired/cancelled
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    orchestrated_task = relationship("OrchestratedTaskDB", back_populates="approvals")

    __table_args__ = (
        Index("idx_approval_task_status", "orchestrated_task_id", "status"),
    )


class JobRunDB(Base):
    """Background job execution audit record."""

    __tablename__ = "job_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    orchestrated_task_id = Column(
        String(36),
        ForeignKey("orchestrated_tasks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    status = Column(String(50), nullable=False, default="pending")  # pending/running/completed/failed/cancelled
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    orchestrated_task = relationship("OrchestratedTaskDB", back_populates="job_runs")

    __table_args__ = (
        Index("idx_jobrun_task_status", "orchestrated_task_id", "status"),
    )


class TaskUsageDB(Base):
    """Cost and resource usage tracking for orchestrated tasks."""

    __tablename__ = "task_usage"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    orchestrated_task_id = Column(
        String(36),
        ForeignKey("orchestrated_tasks.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    model_calls = Column(Integer, nullable=False, default=0)
    tool_calls = Column(Integer, nullable=False, default=0)
    agent_executions = Column(Integer, nullable=False, default=0)
    execution_seconds = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    orchestrated_task = relationship("OrchestratedTaskDB", back_populates="usage")


# ============================================================
# Phase 9: Autonomous Workflows, Scheduler & Long-Running Tasks
# ============================================================

class WorkflowDB(Base):
    """User-created automated workflow definition."""

    __tablename__ = "workflows"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True, default="")
    status = Column(String(30), nullable=False, default="draft")  # draft/active/paused/running/waiting/waiting_approval/completed/failed/cancelled/disabled
    timezone = Column(String(50), nullable=False, default="UTC")
    definition = Column(Text, nullable=False, default="{}")  # JSON workflow definition
    version = Column(Integer, nullable=False, default=1)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    executions = relationship("WorkflowExecutionDB", back_populates="workflow", cascade="all, delete-orphan", lazy="selectin")
    versions = relationship("WorkflowVersionDB", back_populates="workflow", cascade="all, delete-orphan", lazy="selectin")
    triggers = relationship("WorkflowTriggerDB", back_populates="workflow", cascade="all, delete-orphan", lazy="selectin")
    conditions = relationship("WorkflowConditionDB", back_populates="workflow", cascade="all, delete-orphan", lazy="selectin")
    audit_logs = relationship("WorkflowAuditLogDB", back_populates="workflow", cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (
        Index("idx_workflow_user_status", "user_id", "status"),
        Index("idx_workflow_next_run", "next_run_at"),
    )


class WorkflowVersionDB(Base):
    """Versioned snapshot of workflow definition."""

    __tablename__ = "workflow_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    workflow_id = Column(
        String(36), ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version = Column(Integer, nullable=False)
    definition = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    workflow = relationship("WorkflowDB", back_populates="versions")


class WorkflowExecutionDB(Base):
    """Single execution instance of a workflow."""

    __tablename__ = "workflow_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    workflow_id = Column(
        String(36), ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True
    )
    workflow_version = Column(Integer, nullable=False, default=1)
    status = Column(String(30), nullable=False, default="queued")  # queued/running/waiting/waiting_approval/retrying/completed/failed/cancelled
    trigger_type = Column(String(50), nullable=False, default="manual")  # manual/schedule/condition/event
    error = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    last_heartbeat = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Relationships
    workflow = relationship("WorkflowDB", back_populates="executions")
    steps = relationship("WorkflowStepExecutionDB", back_populates="execution", cascade="all, delete-orphan", lazy="selectin")
    checkpoints = relationship("WorkflowCheckpointDB", back_populates="execution", cascade="all, delete-orphan", lazy="selectin")
    notifications = relationship("WorkflowNotificationDB", back_populates="execution", cascade="all, delete-orphan", lazy="selectin")

    __table_args__ = (
        Index("idx_wfexec_workflow_status", "workflow_id", "status"),
        Index("idx_wfexec_status_heartbeat", "status", "last_heartbeat"),
    )


class WorkflowStepExecutionDB(Base):
    """Execution state of a single step within a workflow execution."""

    __tablename__ = "workflow_step_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    execution_id = Column(
        String(36), ForeignKey("workflow_executions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_index = Column(Integer, nullable=False)
    step_id = Column(String(100), nullable=False)
    agent_type = Column(String(100), nullable=False, default="general")
    status = Column(String(30), nullable=False, default="pending")
    retry_count = Column(Integer, nullable=False, default=0)
    result_json = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    execution = relationship("WorkflowExecutionDB", back_populates="steps")


class WorkflowTriggerDB(Base):
    """Trigger configuration for a workflow."""

    __tablename__ = "workflow_triggers"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    workflow_id = Column(
        String(36), ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True
    )
    trigger_type = Column(String(50), nullable=False)  # schedule/condition/event/manual
    configuration = Column(Text, nullable=False, default="{}")
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    workflow = relationship("WorkflowDB", back_populates="triggers")


class WorkflowConditionDB(Base):
    """Condition that can trigger a workflow."""

    __tablename__ = "workflow_conditions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    workflow_id = Column(
        String(36), ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True
    )
    condition_type = Column(String(50), nullable=False)  # equals/greater_than/contains/changed/new_item/status_changed/etc.
    configuration = Column(Text, nullable=False, default="{}")
    last_state = Column(Text, nullable=True)  # JSON snapshot of last known state
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    workflow = relationship("WorkflowDB", back_populates="conditions")


class WorkflowCheckpointDB(Base):
    """Checkpoint for workflow execution recovery."""

    __tablename__ = "workflow_checkpoints"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    execution_id = Column(
        String(36), ForeignKey("workflow_executions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_index = Column(Integer, nullable=False)
    state_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    execution = relationship("WorkflowExecutionDB", back_populates="checkpoints")


class WorkflowNotificationDB(Base):
    """Notification sent for a workflow event."""

    __tablename__ = "workflow_notifications"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    workflow_id = Column(String(36), ForeignKey("workflows.id", ondelete="SET NULL"), nullable=True)
    execution_id = Column(String(36), ForeignKey("workflow_executions.id", ondelete="SET NULL"), nullable=True)
    channel = Column(String(30), nullable=False, default="in_app")  # in_app/email/push/telegram
    notification_type = Column(String(50), nullable=False)
    title = Column(String(200), nullable=False, default="")
    message = Column(Text, nullable=False, default="")
    metadata_json = Column(Text, nullable=True, default="{}")
    read = Column(Boolean, default=False, nullable=False)
    sent_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    workflow = relationship("WorkflowDB")
    execution = relationship("WorkflowExecutionDB", back_populates="notifications")

    __table_args__ = (
        Index("idx_wfnotif_user_read", "user_id", "read"),
    )


class WorkflowAuditLogDB(Base):
    """Immutable audit log for workflow actions."""

    __tablename__ = "workflow_audit_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    workflow_id = Column(String(36), ForeignKey("workflows.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    action = Column(String(50), nullable=False)  # created/edited/activated/paused/resumed/deleted/executed/approved/rejected
    details_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    workflow = relationship("WorkflowDB", back_populates="audit_logs")


# ─── Phase 10: Computer Use Models ──────────────────────────────────────────


class ComputerSessionDB(Base):
    """Computer-use session tracking."""

    __tablename__ = "computer_sessions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    task_id = Column(String(36), nullable=True, index=True)
    workflow_id = Column(String(36), nullable=True, index=True)
    environment_id = Column(String(36), nullable=True)
    status = Column(String(50), nullable=False, default="created")
    current_url = Column(Text, nullable=True, default="")
    active_application = Column(String(200), nullable=True, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    last_activity_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)

    actions = relationship(
        "ComputerActionDB",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ComputerActionDB.created_at",
        lazy="selectin",
    )
    observations = relationship(
        "ComputerObservationDB",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ComputerObservationDB.created_at",
        lazy="selectin",
    )
    checkpoints = relationship(
        "ComputerCheckpointDB",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ComputerCheckpointDB.created_at",
        lazy="selectin",
    )
    approvals = relationship(
        "ComputerApprovalDB",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ComputerApprovalDB.created_at",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_compsess_user_status", "user_id", "status"),
    )


class ComputerActionDB(Base):
    """Computer-use action record."""

    __tablename__ = "computer_actions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    session_id = Column(
        String(36), ForeignKey("computer_sessions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    task_id = Column(String(36), nullable=True)
    action_type = Column(String(50), nullable=False)
    target_reference = Column(Text, nullable=True, default="")
    parameters_json = Column(Text, nullable=True, default="{}")
    status = Column(String(50), nullable=False, default="pending")
    risk_level = Column(String(20), nullable=False, default="read_only")
    result_json = Column(Text, nullable=True, default="{}")
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    session = relationship("ComputerSessionDB", back_populates="actions")

    __table_args__ = (
        Index("idx_compaction_session_type", "session_id", "action_type"),
    )


class ComputerObservationDB(Base):
    """Computer-use observation record."""

    __tablename__ = "computer_observations"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    session_id = Column(
        String(36), ForeignKey("computer_sessions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    observation_type = Column(String(50), nullable=False)
    reference = Column(Text, nullable=True, default="")
    data_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    session = relationship("ComputerSessionDB", back_populates="observations")


class ComputerCheckpointDB(Base):
    """Computer-use session checkpoint for recovery."""

    __tablename__ = "computer_checkpoints"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    session_id = Column(
        String(36), ForeignKey("computer_sessions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    execution_id = Column(String(36), nullable=True)
    state_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    session = relationship("ComputerSessionDB", back_populates="checkpoints")


class ComputerApprovalDB(Base):
    """Computer-use action approval record."""

    __tablename__ = "computer_approvals"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    session_id = Column(
        String(36), ForeignKey("computer_sessions.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    action_id = Column(String(36), nullable=True)
    status = Column(String(50), nullable=False, default="pending")
    action_type = Column(String(50), nullable=True)
    description = Column(Text, nullable=True, default="")
    risk_level = Column(String(20), nullable=False, default="medium")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    session = relationship("ComputerSessionDB", back_populates="approvals")


# ─── Phase 11: Advanced Intelligence, RAG, Personalization & Adaptive Learning ─

class UserProfileDB(Base):
    """User profile with preferences and personalization settings."""

    __tablename__ = "user_profiles"

    user_id = Column(String(100), primary_key=True)
    preferences = Column(Text, nullable=False, default="{}")
    preferred_response_style = Column(String(50), nullable=False, default="balanced")
    preferred_language = Column(String(10), nullable=False, default="en")
    technical_level = Column(String(50), nullable=False, default="intermediate")
    preferred_frameworks = Column(Text, nullable=False, default="[]")
    notification_preferences = Column(Text, nullable=False, default="{}")
    workflow_preferences = Column(Text, nullable=False, default="{}")
    tool_preferences = Column(Text, nullable=False, default="{}")
    negative_preferences = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class KnowledgeDocumentDB(Base):
    """Uploaded document for knowledge retrieval."""

    __tablename__ = "knowledge_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    owner_id = Column(String(100), nullable=False, index=True)
    project_id = Column(String(100), nullable=True, index=True)
    source_type = Column(String(50), nullable=False, default="upload")
    title = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False, default="")
    metadata_json = Column(Text, nullable=True, default="{}")
    chunk_count = Column(Integer, nullable=False, default=0)
    total_chars = Column(Integer, nullable=False, default=0)
    freshness_score = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_knowdoc_owner_project", "owner_id", "project_id"),
    )


class KnowledgeChunkDB(Base):
    """Intelligent chunk of a knowledge document."""

    __tablename__ = "knowledge_chunks"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    document_id = Column(
        String(36),
        ForeignKey("knowledge_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_index = Column(Integer, nullable=False, default=0)
    content = Column(Text, nullable=False)
    section = Column(String(255), nullable=True, default="")
    heading = Column(String(255), nullable=True, default="")
    content_hash = Column(String(64), nullable=False, index=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    embedding_reference = Column(String(100), nullable=True)
    embedding_version = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_kchunk_doc_index", "document_id", "chunk_index"),
    )


class KnowledgeEntityDB(Base):
    """Entity in the knowledge graph."""

    __tablename__ = "knowledge_entities"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    project_id = Column(String(100), nullable=True, index=True)
    entity_type = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_kentity_project_type", "project_id", "entity_type"),
    )


class KnowledgeRelationshipDB(Base):
    """Relationship between knowledge graph entities."""

    __tablename__ = "knowledge_relationships"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    source_entity_id = Column(
        String(36),
        ForeignKey("knowledge_entities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_entity_id = Column(
        String(36),
        ForeignKey("knowledge_entities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    relationship_type = Column(String(50), nullable=False)
    weight = Column(Float, nullable=False, default=1.0)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class EnhancedMemoryDB(Base):
    """Enhanced memory entry with importance, confidence, conflict tracking."""

    __tablename__ = "enhanced_memories"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    owner_id = Column(String(100), nullable=False, index=True)
    scope = Column(String(50), nullable=False, default="user")
    memory_type = Column(String(50), nullable=False, default="semantic")
    content = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False, default=0.8)
    importance = Column(Float, nullable=False, default=0.5)
    source = Column(String(50), nullable=False, default="agent_generated")
    project_id = Column(String(100), nullable=True, index=True)
    status = Column(String(50), nullable=False, default="active")
    last_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_emem_owner_type", "owner_id", "memory_type"),
        Index("idx_emem_owner_status", "owner_id", "status"),
        Index("idx_emem_owner_project", "owner_id", "project_id"),
    )


class ProjectDB(Base):
    """Project workspace for persistent project knowledge."""

    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    owner_id = Column(String(100), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True, default="")
    status = Column(String(50), nullable=False, default="active")
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_project_owner_status", "owner_id", "status"),
    )


class ProjectEntityDB(Base):
    """Entity within a project (document, decision, task, technology, etc.)."""

    __tablename__ = "project_entities"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    project_id = Column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    entity_type = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    content = Column(Text, nullable=True, default="")
    status = Column(String(50), nullable=False, default="active")
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_pentity_project_type", "project_id", "entity_type"),
    )


class TaskOutcomeDB(Base):
    """Task outcome for performance analytics."""

    __tablename__ = "task_outcomes"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    task_id = Column(String(100), nullable=False, index=True)
    task_type = Column(String(100), nullable=False, default="general")
    agent_id = Column(String(100), nullable=True, index=True)
    tool_name = Column(String(100), nullable=True)
    status = Column(String(50), nullable=False, default="pending")
    success = Column(Boolean, nullable=False, default=False)
    duration_seconds = Column(Float, nullable=False, default=0.0)
    verification_score = Column(Float, nullable=False, default=0.0)
    retry_count = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_toutcome_agent_type", "agent_id", "task_type"),
    )


class AgentPerformanceDB(Base):
    """Agent performance analytics record."""

    __tablename__ = "agent_performance"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    agent_id = Column(String(100), nullable=False, index=True)
    task_type = Column(String(100), nullable=False, default="general")
    task_count = Column(Integer, nullable=False, default=0)
    success_count = Column(Integer, nullable=False, default=0)
    failure_count = Column(Integer, nullable=False, default=0)
    success_rate = Column(Float, nullable=False, default=0.0)
    average_duration = Column(Float, nullable=False, default=0.0)
    average_verification_score = Column(Float, nullable=False, default=0.0)
    retry_rate = Column(Float, nullable=False, default=0.0)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_aperf_agent_type", "agent_id", "task_type"),
    )


class ToolPerformanceDB(Base):
    """Tool performance analytics record."""

    __tablename__ = "tool_performance"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    tool_name = Column(String(100), nullable=False, index=True)
    task_type = Column(String(100), nullable=False, default="general")
    call_count = Column(Integer, nullable=False, default=0)
    success_count = Column(Integer, nullable=False, default=0)
    failure_count = Column(Integer, nullable=False, default=0)
    success_rate = Column(Float, nullable=False, default=0.0)
    average_latency_ms = Column(Float, nullable=False, default=0.0)
    timeout_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_tperf_tool_type", "tool_name", "task_type"),
    )


class UserFeedbackDB(Base):
    """User feedback on responses and actions."""

    __tablename__ = "user_feedback"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(100), nullable=False, index=True)
    task_id = Column(String(100), nullable=True)
    rating = Column(Integer, nullable=True)
    feedback_type = Column(String(50), nullable=False, default="general")
    content = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_feedback_user_type", "user_id", "feedback_type"),
    )


# ---------------------------------------------------------------------------
# Phase 16: Skills System & Capability Management
# ---------------------------------------------------------------------------

class SkillDB(Base):
    """Skill definition model - a reusable higher-level capability."""

    __tablename__ = "skills"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(36), nullable=True, index=True)  # NULL = system skill
    name = Column(String(200), nullable=False)
    slug = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False, default="")
    category = Column(String(50), nullable=False, default="general")
    version = Column(String(20), nullable=False, default="1.0.0")
    status = Column(String(20), nullable=False, default="active")  # active/disabled/draft
    owner = Column(String(50), nullable=False, default="system")  # system/user
    configuration = Column(Text, nullable=True, default="{}")  # JSON config
    required_tools = Column(Text, nullable=True, default="[]")  # JSON array
    required_agents = Column(Text, nullable=True, default="[]")  # JSON array
    workflow_id = Column(String(36), nullable=True)  # optional linked workflow
    permissions = Column(Text, nullable=True, default="{}")  # JSON permissions
    input_schema = Column(Text, nullable=True, default="{}")  # JSON schema
    output_schema = Column(Text, nullable=True, default="{}")  # JSON schema
    metadata_json = Column(Text, nullable=True, default="{}")  # JSON metadata
    is_system = Column(Boolean, nullable=False, default=False)
    enabled = Column(Boolean, nullable=False, default=True)
    max_depth = Column(Integer, nullable=False, default=3)
    max_retries = Column(Integer, nullable=False, default=3)
    timeout_seconds = Column(Float, nullable=False, default=300.0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_skill_user_slug", "user_id", "slug", unique=True),
        Index("idx_skill_category", "category"),
    )


class SkillExecutionDB(Base):
    """Skill execution record - tracks each time a skill is run."""

    __tablename__ = "skill_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    skill_id = Column(String(36), nullable=False, index=True)
    skill_version = Column(String(20), nullable=False, default="1.0.0")
    user_id = Column(String(36), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="queued")  # queued/running/completed/failed/cancelled
    input_data = Column(Text, nullable=True, default="{}")  # JSON input
    output_data = Column(Text, nullable=True, default="{}")  # JSON output
    error_message = Column(Text, nullable=True)
    workflow_execution_id = Column(String(36), nullable=True)
    current_step = Column(String(100), nullable=True)
    total_steps = Column(Integer, nullable=False, default=0)
    completed_steps = Column(Integer, nullable=False, default=0)
    agent_calls = Column(Integer, nullable=False, default=0)
    tool_calls = Column(Integer, nullable=False, default=0)
    model_calls = Column(Integer, nullable=False, default=0)
    duration_ms = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_skill_exec_user_status", "user_id", "status"),
        Index("idx_skill_exec_skill", "skill_id"),
    )


# ─── Phase 18: Browser Agent ────────────────────────────────────────────────

class BrowserSessionDB(Base):
    """Persistent browser session record."""
    __tablename__ = "browser_sessions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="created")
    current_url = Column(Text, nullable=True, default="")
    current_title = Column(Text, nullable=True, default="")
    action_count = Column(Integer, nullable=False, default=0)
    navigation_count = Column(Integer, nullable=False, default=0)
    screenshot_count = Column(Integer, nullable=False, default=0)
    download_count = Column(Integer, nullable=False, default=0)
    actions_json = Column(Text, nullable=True, default="[]")
    error = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    last_activity_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_browser_session_user", "user_id"),
        Index("idx_browser_session_status", "status"),
    )


class BrowserAuditLogDB(Base):
    """Browser action audit log."""
    __tablename__ = "browser_audit_log"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    session_id = Column(String(36), nullable=False, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    action_type = Column(String(50), nullable=False)
    target = Column(Text, nullable=True, default="")
    url = Column(Text, nullable=True)
    status = Column(String(20), nullable=False)
    risk_level = Column(String(20), nullable=True, default="read_only")
    requires_approval = Column(Boolean, nullable=False, default=False)
    approval_status = Column(String(20), nullable=True)
    duration_ms = Column(Float, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_browser_audit_session", "session_id"),
        Index("idx_browser_audit_user", "user_id"),
        Index("idx_browser_audit_action", "action_type"),
    )


class BrowserUseTaskDB(Base):
    """Persistent record of an autonomous browser-use task (Phase 24)."""

    __tablename__ = "browser_use_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), nullable=False, index=True)
    task = Column(Text, nullable=False, default="")
    start_url = Column(Text, nullable=True, default="")
    max_steps = Column(Integer, nullable=False, default=10)
    status = Column(String(20), nullable=False, default="queued")
    summary = Column(Text, nullable=True, default="")
    final_url = Column(Text, nullable=True, default="")
    result_json = Column(Text, nullable=True, default="{}")
    error = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True, default="")
    requires_approval = Column(Boolean, nullable=False, default=False)
    approval_reason = Column(Text, nullable=True)
    approval_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_browser_use_task_user", "user_id"),
        Index("idx_browser_use_task_status", "status"),
    )


class WebResearchTaskDB(Base):
    """Persistent record of an autonomous web research & crawl task (Phase 25)."""

    __tablename__ = "web_research_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), nullable=False, index=True)
    query = Column(Text, nullable=False, default="")
    start_urls_json = Column(Text, nullable=False, default="[]")
    mode = Column(String(30), nullable=False, default="crawl")
    max_pages = Column(Integer, nullable=False, default=5)
    max_depth = Column(Integer, nullable=False, default=2)
    status = Column(String(20), nullable=False, default="queued")
    summary = Column(Text, nullable=True, default="")
    evidence_json = Column(Text, nullable=True, default="[]")
    pages_count = Column(Integer, nullable=False, default=0)
    ingested = Column(Boolean, nullable=False, default=False)
    ingested_document_id = Column(String(36), nullable=True)
    result_json = Column(Text, nullable=True, default="{}")
    error = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_web_research_task_user", "user_id"),
        Index("idx_web_research_task_status", "status"),
    )


class ArtifactDB(Base):

    """Generated document artifact model."""
    __tablename__ = "artifacts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    format = Column(String(10), nullable=False)  # pdf, docx, xlsx, pptx
    mime_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False, default=0)
    status = Column(String(20), nullable=False, default="generating")  # generating, ready, failed, deleted, expired
    title = Column(String(500), nullable=False, default="")
    description = Column(Text, nullable=True, default="")
    source = Column(String(50), nullable=True, default="manual")
    sources_json = Column(Text, nullable=True, default="[]")
    checksum = Column(String(64), nullable=True, default="")
    page_count = Column(Integer, nullable=True)
    sheet_count = Column(Integer, nullable=True)
    slide_count = Column(Integer, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_artifact_user", "user_id"),
        Index("idx_artifact_status", "status"),
        Index("idx_artifact_format", "format"),
        Index("idx_artifact_user_status", "user_id", "status"),
    )


# ─── Phase 20: Scheduler & Automation Engine ─────────────────────────────────

class ScheduledTaskDB(Base):
    """Scheduled task definition for recurring/one-time/interval automation."""

    __tablename__ = "scheduled_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True, default="")
    task_type = Column(String(30), nullable=False, default="one_time")
    # one_time / recurring / interval / delay / condition_watch
    schedule_json = Column(Text, nullable=False, default="{}")
    # JSON: {type, frequency, time, day_of_week, day_of_month, interval_seconds, delay_seconds, condition_config}
    timezone = Column(String(50), nullable=False, default="UTC")
    prompt = Column(Text, nullable=False)
    workflow_id = Column(String(36), nullable=True)
    skill_id = Column(String(36), nullable=True)
    agent_type = Column(String(100), nullable=True)
    status = Column(String(30), nullable=False, default="active")
    # active / paused / running / completed / failed / cancelled / expired / waiting_approval
    enabled = Column(Boolean, nullable=False, default=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    last_run_status = Column(String(30), nullable=True)
    run_count = Column(Integer, nullable=False, default=0)
    max_runs = Column(Integer, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)
    retry_delay_seconds = Column(Float, nullable=False, default=60.0)
    timeout_seconds = Column(Float, nullable=False, default=300.0)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    lock_key = Column(String(100), nullable=True, index=True)
    lock_until = Column(DateTime(timezone=True), nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")

    __table_args__ = (
        Index("idx_schedtask_user_status", "user_id", "status"),
        Index("idx_schedtask_next_run", "next_run_at"),
        Index("idx_schedtask_user_enabled", "user_id", "enabled"),
    )


class ScheduledTaskExecutionDB(Base):
    """Execution history record for a scheduled task."""

    __tablename__ = "scheduled_task_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    task_id = Column(
        String(36),
        ForeignKey("scheduled_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(String(36), nullable=False, index=True)
    scheduled_for = Column(DateTime(timezone=True), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(30), nullable=False, default="pending")
    # pending / running / completed / failed / timed_out / cancelled
    result_summary = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    duration_ms = Column(Float, nullable=True)
    execution_metadata_json = Column(Text, nullable=True, default="{}")

    __table_args__ = (
        Index("idx_schedexec_task_status", "task_id", "status"),
        Index("idx_schedexec_user", "user_id", "created_at" if False else "scheduled_for"),
    )


# ─── Phase 21: Long-Running Autonomous Agent Engine ─────────────────────────


class MissionDB(Base):
    """Persistent mission record for long-running autonomous agent work."""

    __tablename__ = "missions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    title = Column(String(500), nullable=False, default="")
    objective = Column(Text, nullable=False)
    description = Column(Text, nullable=True, default="")
    status = Column(String(30), nullable=False, default="draft")
    # draft/planning/ready/running/waiting/waiting_for_approval/paused/
    # replanning/completed/failed/cancelled/expired/timed_out
    priority = Column(String(20), nullable=False, default="normal")
    # low/normal/high/critical

    plan_json = Column(Text, nullable=True, default="{}")
    plan_version = Column(Integer, nullable=False, default=1)
    current_step = Column(Integer, nullable=False, default=0)
    total_steps = Column(Integer, nullable=False, default=0)
    progress = Column(Float, nullable=False, default=0.0)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    paused_at = Column(DateTime(timezone=True), nullable=True)
    failed_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    deadline = Column(DateTime(timezone=True), nullable=True)

    max_runtime = Column(Float, nullable=False, default=3600.0)
    max_steps = Column(Integer, nullable=False, default=50)
    max_tool_calls = Column(Integer, nullable=False, default=200)
    max_model_calls = Column(Integer, nullable=False, default=100)
    max_cost = Column(Float, nullable=True)

    total_tool_calls = Column(Integer, nullable=False, default=0)
    total_model_calls = Column(Integer, nullable=False, default=0)
    total_subagents = Column(Integer, nullable=False, default=0)
    replan_count = Column(Integer, nullable=False, default=0)
    retry_count = Column(Integer, nullable=False, default=0)

    last_heartbeat = Column(DateTime(timezone=True), nullable=True)
    worker_id = Column(String(100), nullable=True)
    lease_until = Column(DateTime(timezone=True), nullable=True)

    error = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    summary_json = Column(Text, nullable=True, default="{}")
    notification_config_json = Column(Text, nullable=True, default="{}")

    __table_args__ = (
        Index("idx_mission_user_status", "user_id", "status"),
        Index("idx_mission_status", "status"),
        Index("idx_mission_worker", "worker_id"),
        Index("idx_mission_heartbeat", "last_heartbeat"),
    )


class MissionTaskDB(Base):
    """Individual task within a mission plan."""

    __tablename__ = "mission_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    mission_id = Column(
        String(36),
        ForeignKey("missions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_number = Column(Integer, nullable=False, default=0)
    title = Column(String(500), nullable=False, default="")
    description = Column(Text, nullable=True, default="")
    status = Column(String(30), nullable=False, default="pending")
    # pending/ready/running/waiting/waiting_for_approval/completed/
    # failed/skipped/blocked/cancelled

    assigned_agent = Column(String(100), nullable=True)
    assigned_skill = Column(String(100), nullable=True)
    required_tools_json = Column(Text, nullable=True, default="[]")

    dependencies_json = Column(Text, nullable=True, default="[]")
    result_json = Column(Text, nullable=True, default="{}")
    verification_status = Column(String(20), nullable=True, default="pending")
    # pending/passed/failed/skipped

    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)
    error = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    metadata_json = Column(Text, nullable=True, default="{}")

    __table_args__ = (
        Index("idx_mtask_mission_step", "mission_id", "step_number"),
        Index("idx_mtask_mission_status", "mission_id", "status"),
    )


class MissionExecutionDB(Base):
    """Execution record for each task execution attempt within a mission."""

    __tablename__ = "mission_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    mission_id = Column(
        String(36),
        ForeignKey("missions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_id = Column(
        String(36),
        ForeignKey("mission_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attempt_number = Column(Integer, nullable=False, default=1)
    worker_id = Column(String(100), nullable=True)
    status = Column(String(30), nullable=False, default="pending")
    # pending/running/completed/failed/cancelled/timed_out

    input_json = Column(Text, nullable=True, default="{}")
    output_json = Column(Text, nullable=True, default="{}")
    error = Column(Text, nullable=True)
    tool_calls_used = Column(Integer, nullable=False, default=0)
    model_calls_used = Column(Integer, nullable=False, default=0)
    duration_ms = Column(Float, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    last_heartbeat = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_mexec_mission_task", "mission_id", "task_id"),
        Index("idx_mexec_worker", "worker_id"),
        Index("idx_mexec_status", "status"),
    )


class MissionCheckpointDB(Base):
    """Checkpoint for mission recovery after crashes/restarts."""

    __tablename__ = "mission_checkpoints"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    mission_id = Column(
        String(36),
        ForeignKey("missions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    checkpoint_number = Column(Integer, nullable=False, default=0)
    plan_version = Column(Integer, nullable=False, default=1)
    current_step = Column(Integer, nullable=False, default=0)
    mission_status = Column(String(30), nullable=False)

    completed_tasks_json = Column(Text, nullable=True, default="[]")
    pending_tasks_json = Column(Text, nullable=True, default="[]")
    task_results_json = Column(Text, nullable=True, default="{}")
    observations_json = Column(Text, nullable=True, default="[]")
    plan_json = Column(Text, nullable=True, default="{}")
    metadata_json = Column(Text, nullable=True, default="{}")

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_mcp_mission_num", "mission_id", "checkpoint_number"),
    )


class MissionEventDB(Base):
    """Event log for mission timeline and observability."""

    __tablename__ = "mission_events"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    mission_id = Column(
        String(36),
        ForeignKey("missions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_id = Column(String(36), nullable=True, index=True)
    event_type = Column(String(50), nullable=False)
    # mission_created/mission_planning/mission_started/mission_task_started/
    # mission_task_completed/mission_task_failed/mission_replanning/
    # mission_waiting/mission_waiting_approval/mission_checkpoint/
    # mission_paused/mission_resumed/mission_completed/mission_failed/
    # mission_cancelled/mission_timed_out/mission_error
    data_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    __table_args__ = (
        Index("idx_mevent_mission_type", "mission_id", "event_type"),
        Index("idx_mevent_created", "mission_id", "created_at"),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# Phase 23: Production Scaling & Reliability
# ═══════════════════════════════════════════════════════════════════════════════


class JobDB(Base):
    """Persistent background job with full lifecycle tracking."""

    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    job_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    mission_id = Column(String(36), nullable=True, index=True)
    task_id = Column(String(36), nullable=True, index=True)
    status = Column(String(20), nullable=False, default="pending", index=True)
    # pending/queued/running/waiting/completed/failed/retrying/cancelled/timed_out/stale/dead_letter
    priority = Column(Integer, nullable=False, default=0)  # higher = more urgent
    attempt = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=3)
    handler = Column(String(200), nullable=True)
    args_json = Column(Text, nullable=True, default="{}")
    kwargs_json = Column(Text, nullable=True, default="{}")
    result_json = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    error_type = Column(String(100), nullable=True)
    worker_id = Column(String(100), nullable=True, index=True)
    heartbeat_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    failed_at = Column(DateTime(timezone=True), nullable=True)
    timeout_at = Column(DateTime(timezone=True), nullable=True)
    next_retry_at = Column(DateTime(timezone=True), nullable=True, index=True)
    idempotency_key = Column(String(255), nullable=True, unique=True, index=True)
    metadata_json = Column(Text, nullable=True, default="{}")

    __table_args__ = (
        Index("idx_job_status_priority", "status", "priority"),
        Index("idx_job_user_status", "user_id", "status"),
        Index("idx_job_worker_heartbeat", "worker_id", "heartbeat_at"),
        Index("idx_job_next_retry", "next_retry_at", "status"),
    )


class WorkerDB(Base):
    """Worker instance registry for heartbeat tracking."""

    __tablename__ = "workers"

    id = Column(String(100), primary_key=True)
    worker_type = Column(String(50), nullable=False, default="general")
    # general/agent/tool/artifact/embedding/browser/python
    status = Column(String(20), nullable=False, default="active")
    # active/idle/stopping/stopped
    hostname = Column(String(255), nullable=True)
    pid = Column(Integer, nullable=True)
    started_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_heartbeat = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    jobs_completed = Column(Integer, nullable=False, default=0)
    jobs_failed = Column(Integer, nullable=False, default=0)
    current_job_id = Column(String(36), nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")


class DistributedLockDB(Base):
    """Database-backed distributed lock with expiration."""

    __tablename__ = "distributed_locks"

    lock_key = Column(String(255), primary_key=True)
    owner = Column(String(100), nullable=False)
    acquired_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    renewal_count = Column(Integer, nullable=False, default=0)
    metadata_json = Column(Text, nullable=True, default="{}")


class MetricsDB(Base):
    """Aggregated metrics for observability dashboard."""

    __tablename__ = "metrics"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    metric_name = Column(String(200), nullable=False, index=True)
    metric_type = Column(String(20), nullable=False)  # counter/gauge/histogram
    value = Column(Float, nullable=False)
    labels_json = Column(Text, nullable=True, default="{}")
    recorded_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    service = Column(String(100), nullable=True, default="aevrix")

    __table_args__ = (
        Index("idx_metrics_name_time", "metric_name", "recorded_at"),
    )


class DeadLetterDB(Base):
    """Dead letter queue for jobs exceeding retry limits."""

    __tablename__ = "dead_letters"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    job_id = Column(String(36), nullable=False, index=True)
    job_type = Column(String(100), nullable=False)
    user_id = Column(String(36), nullable=False, index=True)
    payload_json = Column(Text, nullable=True, default="{}")
    error = Column(Text, nullable=True)
    error_type = Column(String(100), nullable=True)
    attempts = Column(Integer, nullable=False, default=0)
    failure_reason = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    resolved = Column(Boolean, nullable=False, default=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(String(36), nullable=True)


class AuditTrailDB(Base):
    """Production audit trail for all state changes."""

    __tablename__ = "audit_trail"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(100), nullable=False, index=True)
    entity_id = Column(String(36), nullable=False, index=True)
    user_id = Column(String(36), nullable=True, index=True)
    action = Column(String(50), nullable=False)
    old_value_json = Column(Text, nullable=True)
    new_value_json = Column(Text, nullable=True)
    request_id = Column(String(100), nullable=True)
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    __table_args__ = (
        Index("idx_audit_entity", "entity_type", "entity_id"),
        Index("idx_audit_user_time", "user_id", "created_at"),
    )


class RateLimitDB(Base):
    """Persistent rate limiting for distributed environments."""

    __tablename__ = "rate_limits"

    id = Column(String(255), primary_key=True)
    user_id = Column(String(36), nullable=False, index=True)
    endpoint = Column(String(100), nullable=False)
    window_start = Column(DateTime(timezone=True), nullable=False)
    request_count = Column(Integer, nullable=False, default=0)
    max_requests = Column(Integer, nullable=False)
    window_seconds = Column(Integer, nullable=False, default=60)

    __table_args__ = (
        Index("idx_ratelimit_user_endpoint", "user_id", "endpoint", "window_start"),
    )
