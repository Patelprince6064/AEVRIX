"""SQLAlchemy database models for NOVA Agent."""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from backend.app.db.database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Conversation(Base):
    """Conversation session model."""

    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid, index=True)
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
