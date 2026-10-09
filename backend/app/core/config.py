"""Application configuration via pydantic-settings."""
import json
import os
from functools import lru_cache
from typing import List, Optional, Union
from pydantic import field_validator

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """AEVRIX Backend Settings."""

    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = False

    # Security
    JWT_SECRET: str = "CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING"
    SECRET_KEY: str = "CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING"

    # Feature Flags
    ENABLE_MULTI_AGENT: bool = True
    ENABLE_WORKFLOWS: bool = True
    ENABLE_COMPUTER_USE: bool = True
    ENABLE_WEB_SEARCH: bool = True
    ENABLE_CODE_EXECUTION: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./nova.db"

    # LLM Settings
    LLM_PROVIDER: str = "openai"  # 'openai' | 'mock'
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "openai/gpt-oss-20b"
    LLM_BASE_URL: str | None = "https://api.groq.com/openai/v1"

    # Phase 2 & 3: Safety Limits & Execution Controls
    MAX_TOOL_CALLS_PER_TURN: int = 10
    MAX_AGENT_STEPS: int = 15
    MAX_RETRIES_PER_ACTION: int = 2
    AGENT_TIMEOUT_SECONDS: float = 120.0
    TOOL_TIMEOUT_SECONDS: float = 30.0

    # Phase 3: Autonomous Agent Flags
    ENABLE_PLANNING: bool = True
    ENABLE_REPLANNING: bool = True
    ENABLE_AGENT_ACTIVITY: bool = True

    # Phase 4: Web Search, Browser Automation & Web Research
    SEARCH_PROVIDER: str = "duckduckgo"  # 'duckduckgo' | 'mock' | 'tavily'
    SEARCH_API_KEY: str = ""
    MAX_SEARCH_RESULTS: int = 10
    MAX_SEARCHES_PER_TASK: int = 5
    SEARCH_TIMEOUT_SECONDS: float = 20.0
    PAGE_TIMEOUT_SECONDS: float = 20.0
    MAX_PAGES_PER_TASK: int = 10
    MAX_BROWSER_ACTIONS: int = 30
    MAX_NAVIGATION_DEPTH: int = 10
    WEB_CACHE_TTL_SECONDS: float = 300.0
    BROWSER_HEADLESS: bool = True
    BROWSER_TIMEOUT_SECONDS: float = 30.0

    # Phase 5: Files, Documents, Python & Sandbox Code Execution
    MAX_FILE_SIZE_MB: int = 50
    MAX_TOTAL_USER_STORAGE_MB: int = 500
    STORAGE_PATH: str = "data/uploads"
    GENERATED_FILES_PATH: str = "data/generated"
    CODE_EXECUTION_TIMEOUT_SECONDS: float = 30.0
    CODE_MEMORY_LIMIT_MB: int = 512
    CODE_CPU_LIMIT: int = 1
    MAX_OUTPUT_SIZE_MB: int = 10
    MAX_FILES_CREATED: int = 20
    SANDBOX_NETWORK_ENABLED: bool = False
    MAX_DOCUMENT_CHARS: int = 30000
    MAX_FILE_SEARCH_RESULTS: int = 10

    # Phase 6: Persistent Memory, Knowledge Retrieval & Personalization
    MEMORY_ENABLED: bool = True
    MEMORY_BACKEND: str = "sqlite"  # 'sqlite' | 'pgvector'
    MEMORY_PERSIST_PATH: str = "data/memory"
    MAX_MEMORIES_PER_RECALL: int = 8
    MAX_MEMORY_TOKENS: int = 2000
    MEMORY_MIN_IMPORTANCE: float = 0.60
    MEMORY_MIN_CONFIDENCE: float = 0.70
    MEMORY_DEFAULT_EXPIRATION_DAYS: Optional[int] = None
    EMBEDDING_PROVIDER: str = "fastembed"  # 'fastembed' | 'openai' | 'mock'
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DIMENSIONS: int = 384
    MAX_DOCUMENT_CHUNKS: int = 8
    MAX_KNOWLEDGE_TOKENS: int = 6000
    DOCUMENT_CHUNK_SIZE: int = 800
    DOCUMENT_CHUNK_OVERLAP: int = 100

    # Phase 17: Advanced Memory & Personalization
    MEMORY_MAX_WRITES_PER_REQUEST: int = 5
    MEMORY_MAX_UPDATES: int = 10
    MEMORY_MAX_RETRIEVAL_TIME: float = 5.0
    MEMORY_AUDIT_LOG_RETENTION_DAYS: int = 90
    MEMORY_CONSOLIDATION_ENABLED: bool = True

    # Phase 7: Self-Evaluation, Verification, Reflection & Quality Control
    EVALUATION_ENABLED: bool = True
    EVALUATION_LEVEL: str = "adaptive"  # 'low' | 'medium' | 'high' | 'adaptive'
    EVALUATION_MODEL: str = ""  # uses LLM_MODEL if empty
    EVALUATION_TEMPERATURE: float = 0.0
    MAX_AGENT_RETRIES: int = 3
    MAX_TOOL_RETRIES: int = 2
    MAX_VERIFICATION_RETRIES: int = 2
    MAX_REFLECTION_CYCLES: int = 3
    MIN_QUALITY_GATE_SCORE: float = 0.65

    # Phase 8: Multi-Agent Orchestration, Delegation & Advanced Task Execution
    ENABLE_PARALLEL_EXECUTION: bool = True
    ENABLE_HUMAN_APPROVAL: bool = True
    MAX_CONCURRENT_AGENTS: int = 4
    MAX_AGENT_TASKS: int = 20
    MAX_DELEGATION_DEPTH: int = 3
    MAX_TOTAL_RETRIES: int = 9
    MAX_TASK_DURATION: float = 600.0       # seconds for full orchestrated task
    MAX_AGENT_DURATION: float = 120.0      # seconds per individual agent execution
    MAX_TOOL_CALLS_PER_AGENT: int = 15
    MAX_MODEL_CALLS_PER_TASK: int = 30
    AGENT_HEARTBEAT_TIMEOUT: float = 60.0  # seconds before stall detection
    ORCHESTRATION_POLL_INTERVAL: float = 1.0  # scheduler tick interval in seconds
    MAX_TASK_QUEUE_SIZE: int = 100
    MAX_PARALLEL_SUBTASKS: int = 6
    APPROVAL_EXPIRY_SECONDS: float = 300.0  # 5 minutes before approval expires

    # Phase 14: Multi-Agent Orchestration Engine
    ENABLE_LLM_ORCHESTRATION: bool = True           # Use LLM for task decomposition
    ENABLE_DOCUMENT_AGENT: bool = True               # Enable RAG/document agent
    ENABLE_VERIFICATION_AGENT: bool = True           # Enable verification agent
    ORCHESTRATION_MAX_AGENTS_PER_TASK: int = 6       # Max agents per orchestrated task
    ORCHESTRATION_MAX_STEPS: int = 12                 # Max orchestration steps
    ORCHESTRATION_MAX_LLM_CALLS: int = 20             # Max LLM calls per orchestration
    ORCHESTRATION_AGENT_TIMEOUT: float = 120.0        # Per-agent timeout in orchestration
    ORCHESTRATION_VERIFICATION_ENABLED: bool = True   # Auto-verify multi-agent results
    ORCHESTRATION_AUTO_ROUTE: bool = True             # Auto-route complex tasks to multi-agent
    ORCHESTRATION_COMPLEXITY_THRESHOLD: float = 0.6   # Threshold for multi-agent routing

    # Phase 9: Autonomous Workflows, Scheduler, Proactive Agents & Long-Running Tasks
    MAX_ACTIVE_WORKFLOWS: int = 50
    MAX_WORKFLOW_EXECUTIONS: int = 200
    MAX_WORKFLOW_DURATION: float = 3600.0       # 1 hour max per execution
    MAX_WORKFLOW_STEPS: int = 20
    MAX_WORKFLOW_RETRIES: int = 3
    MAX_CONCURRENT_WORKFLOWS: int = 5
    WORKFLOW_HEARTBEAT_TIMEOUT: float = 120.0
    SCHEDULER_POLL_INTERVAL: float = 30.0      # seconds between scheduler ticks
    DEFAULT_WORKFLOW_TIMEZONE: str = "UTC"
    NOTIFICATION_RATE_LIMIT: int = 10           # per hour per user
    MAX_CONDITION_CHECKS_PER_HOUR: int = 60
    WORKFLOW_LOCK_TIMEOUT: float = 300.0        # distributed lock TTL
    WORKFLOW_CHECKPOINT_INTERVAL: float = 10.0  # seconds between checkpoints
    APPROVAL_EXPIRY_WORKFLOW: float = 86400.0   # 24 hours for workflow approvals
    MISSED_SCHEDULE_POLICY: str = "skip"        # 'skip' | 'catch_up' | 'run_once'

    # Phase 10: Computer Use, Browser Automation & Desktop Interaction
    MAX_COMPUTER_ACTIONS_PER_SESSION: int = 100
    MAX_COMPUTER_SESSION_DURATION: float = 3600.0
    MAX_COMPUTER_TABS: int = 10
    MAX_COMPUTER_DOWNLOADS: int = 20
    MAX_COMPUTER_UPLOADS: int = 10
    MAX_COMPUTER_NAVIGATIONS: int = 50
    MAX_COMPUTER_SCREENSHOTS: int = 50
    MAX_CONCURRENT_COMPUTER_SESSIONS: int = 3
    COMPUTER_USE_DRY_RUN: bool = False
    COMPUTER_APPROVAL_EXPIRY: float = 300.0
    COMPUTER_USE_ALLOWED_DOMAINS: List[str] = []
    COMPUTER_USE_BLOCKED_DOMAINS: List[str] = []

    # Phase 18: Browser Agent
    BROWSER_ENABLED: bool = True
    BROWSER_HEADLESS: bool = True
    BROWSER_TIMEOUT_SECONDS: float = 30.0
    BROWSER_NAVIGATION_TIMEOUT: float = 20.0
    BROWSER_ACTION_TIMEOUT: float = 10.0
    BROWSER_SESSION_TIMEOUT: float = 3600.0
    BROWSER_MAX_ACTIONS: int = 100
    BROWSER_MAX_NAVIGATIONS: int = 50
    BROWSER_MAX_SCREENSHOTS: int = 50
    BROWSER_MAX_DOWNLOADS: int = 20
    BROWSER_MAX_SESSIONS: int = 5
    BROWSER_ALLOW_PRIVATE_IPS: bool = False
    BROWSER_BLOCKED_DOMAINS: List[str] = []
    BROWSER_SCREENSHOT_DIR: str = "data/browser_screenshots"
    BROWSER_DOWNLOAD_DIR: str = "data/browser_downloads"

    # Phase 24: Browser Use integration (autonomous LLM-driven browser tasks)
    BROWSER_USE_ENABLED: bool = True
    BROWSER_USE_MODEL: str = ""
    BROWSER_USE_MAX_STEPS: int = 15
    BROWSER_USE_TIMEOUT_SECONDS: float = 300.0
    BROWSER_USE_MAX_CONCURRENT_TASKS: int = 2
    BROWSER_USE_ALLOWED_DOMAINS: List[str] = []
    BROWSER_USE_REQUIRE_APPROVAL: bool = True

    # Phase 25: Crawl4AI Web Research & Knowledge Ingestion
    CRAWL4AI_ENABLED: bool = True
    CRAWL_MAX_PAGES: int = 5
    CRAWL_MAX_DEPTH: int = 2
    CRAWL_TASK_TIMEOUT_SECONDS: float = 180.0
    CRAWL_MAX_CONCURRENT_TASKS: int = 3
    CRAWL_MAX_RESPONSE_BYTES: int = 5 * 1024 * 1024
    CRAWL_MAX_REDIRECTS: int = 5
    CRAWL_ALLOWED_DOMAINS: List[str] = []
    CRAWL_DEFAULT_INGESTION_ENABLED: bool = False
    CRAWL_USER_AGENT: str = "AEVRIX-ResearchBot/1.0"


    # Phase 11: Advanced Intelligence, RAG, Personalization & Adaptive Learning
    INTELLIGENCE_ENABLED: bool = True
    MAX_CONTEXT_TOKENS: int = 12000
    MAX_MEMORY_ITEMS: int = 50
    MAX_RETRIEVAL_RESULTS: int = 10
    RERANK_TOP_K: int = 10
    MEMORY_RETENTION_DAYS: int = 90
    TEMP_MEMORY_RETENTION_HOURS: int = 24
    KNOWLEDGE_FRESHNESS_THRESHOLD_HOURS: float = 168.0
    CACHE_TTL: float = 300.0
    SEMANTIC_CACHE_TTL: float = 600.0
    MAX_GRAPH_DEPTH: int = 4
    MIN_ROUTING_SAMPLE_SIZE: int = 5
    CONFIDENCE_THRESHOLD: float = 0.55
    KNOWLEDGE_CHUNK_SIZE: int = 800
    KNOWLEDGE_CHUNK_OVERLAP: int = 100
    MAX_KNOWLEDGE_DOCUMENTS: int = 100
    MAX_KNOWLEDGE_CHUNKS: int = 5000
    ENABLE_KNOWLEDGE_GRAPH: bool = True
    ENABLE_SEMANTIC_CACHE: bool = True
    ENABLE_ADAPTIVE_ROUTING: bool = True
    ENABLE_PERSONALIZATION: bool = True
    ENABLE_WORKFLOW_LEARNING: bool = True
    INTELLIGENCE_TELEMETRY_MAX_EVENTS: int = 10000
    PROJECT_MAX_DOCUMENTS: int = 50
    PROJECT_MAX_ENTITIES: int = 500

    # Phase 16: Skills System & Capability Management
    MAX_SKILLS_PER_USER: int = 50
    MAX_SKILL_EXECUTIONS: int = 200
    MAX_SKILL_DEPTH: int = 10
    MAX_SKILL_CONCURRENT: int = 5
    SKILL_EXECUTION_TIMEOUT: float = 600.0
    SKILL_DISCOVERY_CONFIDENCE_THRESHOLD: float = 0.3
    ENABLE_SKILL_DISCOVERY: bool = True
    ENABLE_SKILL_AUTO_SELECT: bool = True
    SKILL_AUDIT_LOG_RETENTION_DAYS: int = 90

    # Phase 20: Scheduler & Automation Engine
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_POLL_INTERVAL: float = 30.0
    MAX_SCHEDULED_TASKS_PER_USER: int = 50
    MAX_SCHEDULED_TASK_EXECUTIONS: int = 200
    SCHEDULER_MAX_CONCURRENT_EXECUTIONS: int = 5
    SCHEDULER_TASK_TIMEOUT: float = 300.0
    SCHEDULER_RETRY_DELAY: float = 60.0
    SCHEDULER_APPROVAL_EXPIRY: float = 3600.0

    # Phase 21: Long-Running Autonomous Agent Engine
    MISSIONS_ENABLED: bool = True
    MAX_ACTIVE_MISSIONS_PER_USER: int = 5
    MAX_GLOBAL_ACTIVE_MISSIONS: int = 20
    MISSION_MAX_RUNTIME: float = 3600.0
    MISSION_MAX_STEPS: int = 50
    MISSION_MAX_TOOL_CALLS: int = 200
    MISSION_MAX_MODEL_CALLS: int = 100
    MISSION_MAX_SUBAGENTS: int = 10
    MISSION_MAX_RETRIES: int = 3
    MISSION_RETRY_BACKOFF_BASE: float = 2.0
    MISSION_RETRY_MAX_DELAY: float = 120.0
    MISSION_HEARTBEAT_TIMEOUT: float = 120.0
    MISSION_CHECKPOINT_INTERVAL: float = 10.0
    MISSION_APPROVAL_TIMEOUT: float = 3600.0
    MISSION_PLANNING_TIMEOUT: float = 120.0
    MISSION_VERIFICATION_ENABLED: bool = True
    MISSION_REPLANNING_ENABLED: bool = True
    MISSION_MAX_REPLANS: int = 5
    MISSION_DATA_RETENTION_DAYS: int = 90

    # Phase 22: Advanced Security & Sandboxing
    SECURITY_ENABLED: bool = True
    SECURITY_POLICY_VERSION: str = "22.0"
    TOOL_GATEWAY_ENABLED: bool = True
    SANDBOX_DEFAULT_TIMEOUT: float = 30.0
    SANDBOX_DEFAULT_MEMORY_MB: int = 512
    SANDBOX_MAX_TIMEOUT: float = 120.0
    SANDBOX_NETWORK_DEFAULT: str = "deny"
    SECRET_REDACTION_ENABLED: bool = True
    SSRF_PROTECTION_ENABLED: bool = True
    PROMPT_INJECTION_DEFENSE_ENABLED: bool = True
    SECURITY_MONITORING_ENABLED: bool = True
    AUDIT_LOGGING_ENABLED: bool = True
    MAX_LOGIN_ATTEMPTS: int = 10
    LOGIN_LOCKOUT_DURATION: float = 900.0
    MAX_PASSWORD_LENGTH: int = 128
    MIN_PASSWORD_LENGTH: int = 8
    SECURITY_AUDIT_MAX_EVENTS: int = 50000
    ARCHIVE_MAX_FILES: int = 100
    ARCHIVE_MAX_EXTRACT_SIZE: int = 104857600
    FILE_UPLOAD_SCAN_ENABLED: bool = True

    # Phase 19: Document & Artifact Generation System
    ARTIFACTS_ENABLED: bool = True
    MAX_PDF_SIZE_MB: int = 20
    MAX_DOCX_SIZE_MB: int = 20
    MAX_XLSX_SIZE_MB: int = 20
    MAX_PPTX_SIZE_MB: int = 50
    MAX_GENERATION_TIME: float = 120.0
    MAX_ARTIFACTS_PER_USER: int = 100
    MAX_ARTIFACTS_PER_REQUEST: int = 5
    ARTIFACT_EXPIRY_DEFAULT_HOURS: Optional[int] = None
    ARTIFACT_EXPIRY_MAX_HOURS: int = 720  # 30 days

    # Phase 23: Production Scaling & Reliability
    # Worker System
    WORKER_ENABLED: bool = True
    WORKER_COUNT: int = 2
    WORKER_POLL_INTERVAL: float = 2.0
    WORKER_HEARTBEAT_INTERVAL: float = 15.0
    WORKER_STALE_THRESHOLD: float = 60.0
    WORKER_SHUTDOWN_TIMEOUT: float = 30.0

    # Job System
    JOB_MAX_RETRIES: int = 3
    JOB_RETRY_BACKOFF_BASE: float = 2.0
    JOB_RETRY_MAX_DELAY: float = 120.0
    JOB_VISIBILITY_TIMEOUT: float = 300.0
    JOB_MAX_AGE_HOURS: float = 24.0
    DEAD_LETTER_ENABLED: bool = True
    DEAD_LETTER_MAX_AGE_DAYS: int = 7

    # Distributed Locking
    LOCK_DEFAULT_TIMEOUT: float = 300.0
    LOCK_RENEWAL_INTERVAL: float = 30.0
    LOCK_MAX_ACQUIRE_WAIT: float = 10.0

    # Concurrency Limits
    MAX_CONCURRENT_JOBS: int = 20
    MAX_CONCURRENT_MISSIONS: int = 10
    MAX_CONCURRENT_BROWSER_JOBS: int = 3
    MAX_CONCURRENT_PYTHON_JOBS: int = 5
    MAX_CONCURRENT_ARTIFACT_JOBS: int = 5
    MAX_CONCURRENT_EMBEDDING_JOBS: int = 3
    MAX_CONCURRENT_WEB_REQUESTS: int = 10
    MAX_CONCURRENT_LLM_CALLS: int = 8

    # User Quotas
    QUOTA_MAX_ACTIVE_MISSIONS: int = 5
    QUOTA_MAX_DAILY_TASKS: int = 100
    QUOTA_MAX_FILE_STORAGE_MB: int = 500
    QUOTA_MAX_CONCURRENT_JOBS: int = 5
    QUOTA_MAX_ARTIFACT_SIZE_MB: int = 50
    QUOTA_MAX_BROWSER_ACTIONS: int = 50
    QUOTA_MAX_PYTHON_RUNTIME_SECONDS: float = 300.0
    QUOTA_MAX_LLM_CALLS_PER_HOUR: int = 200

    # Backpressure
    BACKPRESSURE_QUEUE_LIMIT: int = 500
    BACKPRESSURE_ENABLED: bool = True
    BACKPRESSURE_REJECT_THRESHOLD: float = 0.9

    # Health Checks
    HEALTH_CHECK_ENABLED: bool = True
    READINESS_CHECK_ENABLED: bool = True
    HEALTH_CHECK_TIMEOUT: float = 5.0

    # Observability & Metrics
    METRICS_ENABLED: bool = True
    METRICS_RETENTION_HOURS: int = 24
    STRUCTURED_LOGGING_ENABLED: bool = True
    LOG_LEVEL: str = "INFO"
    TRACE_ENABLED: bool = True
    ALERTING_ENABLED: bool = False

    # Timeouts
    HTTP_REQUEST_TIMEOUT: float = 30.0
    DATABASE_QUERY_TIMEOUT: float = 10.0
    LLM_REQUEST_TIMEOUT: float = 60.0
    BROWSER_TASK_TIMEOUT: float = 120.0
    PYTHON_EXECUTION_TIMEOUT: float = 60.0
    ARTIFACT_GENERATION_TIMEOUT: float = 120.0
    QUEUE_OPERATION_TIMEOUT: float = 5.0
    FILE_PROCESSING_TIMEOUT: float = 300.0

    # Graceful Shutdown
    GRACEFUL_SHUTDOWN_ENABLED: bool = True
    GRACEFUL_SHUTDOWN_TIMEOUT: float = 30.0

    # Cache
    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: float = 300.0
    CACHE_MAX_SIZE: int = 1000

    # Database Pooling
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: float = 10.0
    DB_POOL_RECYCLE: float = 3600.0

    # File Storage
    FILE_STORAGE_BACKEND: str = "local"  # 'local' | 's3'
    TEMP_FILE_MAX_AGE_HOURS: float = 24.0
    FILE_CLEANUP_INTERVAL_HOURS: float = 1.0

    # Google OAuth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    # CORS
    CORS_ORIGINS: Union[str, List[str]] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://localhost",
    ]

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def resolve_database_url(cls, v: str) -> str:
        if isinstance(v, str):
            if v.startswith("postgres://"):
                v = v.replace("postgres://", "postgresql+asyncpg://", 1)
            elif v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
                v = v.replace("postgresql://", "postgresql+asyncpg://", 1)
            if ":///./" in v:
                prefix, rel_file = v.split(":///./", 1)
                root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
                abs_db = os.path.join(root_dir, rel_file).replace("\\", "/")
                return f"{prefix}:///{abs_db}"
        return v

    @field_validator("CORS_ORIGINS", mode="after")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.strip().startswith("["):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
