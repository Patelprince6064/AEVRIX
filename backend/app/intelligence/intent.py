"""Intent classification for user requests."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class IntentType(str, Enum):
    QUESTION = "question"
    TASK = "task"
    CLARIFICATION = "clarification"
    FEEDBACK = "feedback"
    MEMORY_COMMAND = "memory_command"
    PROJECT_COMMAND = "project_command"
    CODE_HELP = "code_help"
    EXPLORATION = "exploration"
    CREATION = "creation"
    ANALYSIS = "analysis"
    UNKNOWN = "unknown"


class TaskComplexity(str, Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    MULTI_STEP = "multi_step"
    LONG_RUNNING = "long_running"


@dataclass
class IntentResult:
    intent_type: IntentType
    confidence: float
    task_complexity: TaskComplexity = TaskComplexity.SIMPLE
    requires_tools: bool = False
    requires_multi_agent: bool = False
    requires_human_approval: bool = False
    domain: str = ""
    sub_intents: List[IntentType] = field(default_factory=list)


class IntentClassifier:
    """Classifies user intent from message text using heuristic analysis."""

    MEMORY_TRIGGERS = [
        "remember", "note that", "save", "store", "recall", "forget",
        "what did i say", "what do you know about",
    ]
    PROJECT_TRIGGERS = [
        "project", "architecture", "codebase", "repository", "code",
        "implement", "refactor", "deploy", "build", "test", "fix",
    ]
    QUESTION_TRIGGERS = [
        "what", "how", "why", "when", "where", "which", "who",
        "explain", "describe", "tell me", "can you",
    ]
    FEEDBACK_TRIGGERS = [
        "wrong", "incorrect", "that was", "don't do", "stop",
        "thumbs up", "thumbs down", "good", "bad", "great",
    ]
    CODE_TRIGGERS = [
        "write code", "code", "function", "class", "implement",
        "debug", "error", "compile", "syntax", "api", "endpoint",
    ]

    def classify(self, text: str, conversation_history: Optional[List[str]] = None) -> IntentResult:
        lower = text.lower().strip()

        scores: Dict[IntentType, float] = {
            IntentType.QUESTION: 0.0,
            IntentType.TASK: 0.0,
            IntentType.FEEDBACK: 0.0,
            IntentType.MEMORY_COMMAND: 0.0,
            IntentType.PROJECT_COMMAND: 0.0,
            IntentType.CODE_HELP: 0.0,
            IntentType.CREATION: 0.0,
            IntentType.ANALYSIS: 0.0,
        }

        for trigger in self.QUESTION_TRIGGERS:
            if lower.startswith(trigger) or f" {trigger} " in lower:
                scores[IntentType.QUESTION] += 0.3

        for trigger in self.MEMORY_TRIGGERS:
            if trigger in lower:
                scores[IntentType.MEMORY_COMMAND] += 0.4

        for trigger in self.PROJECT_TRIGGERS:
            if trigger in lower:
                scores[IntentType.PROJECT_COMMAND] += 0.2
                scores[IntentType.TASK] += 0.15

        for trigger in self.FEEDBACK_TRIGGERS:
            if trigger in lower:
                scores[IntentType.FEEDBACK] += 0.4

        for trigger in self.CODE_TRIGGERS:
            if trigger in lower:
                scores[IntentType.CODE_HELP] += 0.3

        creation_words = ["create", "make", "build", "generate", "write", "add", "new"]
        for w in creation_words:
            if w in lower:
                scores[IntentType.CREATION] += 0.25
                scores[IntentType.TASK] += 0.15

        analysis_words = ["analyze", "compare", "evaluate", "review", "assess", "check"]
        for w in analysis_words:
            if w in lower:
                scores[IntentType.ANALYSIS] += 0.25

        best_intent = max(scores, key=lambda k: scores[k])
        best_score = scores[best_intent]

        if best_score < 0.15:
            best_intent = IntentType.UNKNOWN
            best_score = 0.3

        confidence = min(best_score, 1.0)

        complexity = self._estimate_complexity(lower, scores)
        requires_tools = best_intent in (IntentType.TASK, IntentType.CODE_HELP, IntentType.CREATION, IntentType.ANALYSIS)
        requires_multi_agent = complexity in (TaskComplexity.COMPLEX, TaskComplexity.MULTI_STEP, TaskComplexity.LONG_RUNNING)
        requires_human_approval = best_intent == IntentType.TASK and complexity in (TaskComplexity.COMPLEX, TaskComplexity.LONG_RUNNING)

        return IntentResult(
            intent_type=best_intent,
            confidence=confidence,
            task_complexity=complexity,
            requires_tools=requires_tools,
            requires_multi_agent=requires_multi_agent,
            requires_human_approval=requires_human_approval,
            domain=self._detect_domain(lower),
        )

    def _estimate_complexity(self, text: str, scores: Dict[IntentType, float]) -> TaskComplexity:
        multi_step_words = ["then", "after that", "also", "and then", "first", "step", "workflow"]
        complex_words = ["complex", "advanced", "full", "complete", "entire", "system"]
        long_words = ["deploy", "migrate", "refactor", "long-running", "background", "schedule"]

        has_multi = any(w in text for w in multi_step_words)
        has_complex = any(w in text for w in complex_words)
        has_long = any(w in text for w in long_words)

        tool_count = text.count(" and ")
        if tool_count > 3:
            has_multi = True

        if has_long:
            return TaskComplexity.LONG_RUNNING
        if has_complex and has_multi:
            return TaskComplexity.MULTI_STEP
        if has_multi:
            return TaskComplexity.MULTI_STEP
        if has_complex:
            return TaskComplexity.COMPLEX
        if scores.get(IntentType.TASK, 0) > 0.3:
            return TaskComplexity.MODERATE
        return TaskComplexity.SIMPLE

    def _detect_domain(self, text: str) -> str:
        domains = {
            "code": ["code", "function", "class", "api", "endpoint", "debug", "compile", "error"],
            "data": ["data", "csv", "database", "sql", "query", "analyze", "chart", "graph"],
            "web": ["website", "url", "browser", "scrape", "search", "page", "http"],
            "file": ["file", "upload", "document", "pdf", "excel", "read", "write"],
            "memory": ["remember", "memory", "note", "recall", "preference"],
            "project": ["project", "architecture", "design", "planning", "workflow"],
        }
        for domain, keywords in domains.items():
            if any(kw in text for kw in keywords):
                return domain
        return "general"
