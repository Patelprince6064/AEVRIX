"""Main context manager orchestrating the full intelligence context pipeline."""
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from backend.app.intelligence.confidence import ConfidenceEngine, ConfidenceEstimate
from backend.app.intelligence.context_builder import ContextBuilder, ContextPackage
from backend.app.intelligence.context_budget import ContextBudgetManager
from backend.app.intelligence.context_compressor import ContextCompressor
from backend.app.intelligence.context_ranker import ContextRanker
from backend.app.intelligence.entity_extractor import EntityExtractor, EntityExtractionResult
from backend.app.intelligence.intent import IntentClassifier, IntentResult
from backend.app.intelligence.relevance import RelevanceScorer

logger = logging.getLogger("nova.intelligence.context")


@dataclass
class ContextRequest:
    user_id: str
    user_message: str
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None
    conversation_history: Optional[List[Dict[str, str]]] = None
    system_instructions: str = ""
    explicit_instructions: Optional[List[str]] = None
    current_task_state: Optional[str] = None


@dataclass
class ContextResponse:
    intent: IntentResult
    entities: EntityExtractionResult
    context_package: ContextPackage
    confidence: ConfidenceEstimate
    retrieval_queries: List[str] = field(default_factory=list)


class IntelligenceContextManager:
    """Orchestrates the full intelligence context pipeline:
    Intent Understanding -> Entity Extraction -> Context Building -> Confidence Estimation.
    """

    def __init__(
        self,
        intent_classifier: Optional[IntentClassifier] = None,
        entity_extractor: Optional[EntityExtractor] = None,
        context_builder: Optional[ContextBuilder] = None,
        confidence_engine: Optional[ConfidenceEngine] = None,
        relevance_scorer: Optional[RelevanceScorer] = None,
    ):
        self.intent_classifier = intent_classifier or IntentClassifier()
        self.entity_extractor = entity_extractor or EntityExtractor()
        self.context_builder = context_builder or ContextBuilder()
        self.confidence_engine = confidence_engine or ConfidenceEngine()
        self.relevance_scorer = relevance_scorer or RelevanceScorer()

    async def build_context(
        self,
        request: ContextRequest,
        retrieved_memories: Optional[str] = None,
        retrieved_knowledge: Optional[str] = None,
        task_history: Optional[str] = None,
        project_context: Optional[str] = None,
        user_preferences: Optional[str] = None,
        tool_results: Optional[str] = None,
    ) -> ContextResponse:
        logger.info(f"Building context for user {request.user_id}")

        intent = self.intent_classifier.classify(
            request.user_message,
            request.conversation_history,
        )
        logger.debug(f"Intent: {intent.intent_type.value} (confidence={intent.confidence:.2f})")

        entities = self.entity_extractor.extract(request.user_message)
        logger.debug(f"Extracted {len(entities.entities)} entities")

        retrieval_queries = self._generate_retrieval_queries(
            request.user_message, intent, entities
        )

        context_package = self.context_builder.build_context(
            user_request=request.user_message,
            retrieved_memories=retrieved_memories,
            retrieved_knowledge=retrieved_knowledge,
            task_history=task_history,
            conversation_history=request.conversation_history,
            project_context=project_context,
            user_preferences=user_preferences,
            tool_results=tool_results,
            system_instructions=request.system_instructions,
            current_task_state=request.current_task_state,
            explicit_instructions=request.explicit_instructions,
        )

        confidence = self.confidence_engine.estimate(
            retrieval_scores=self._extract_retrieval_scores(retrieved_memories, retrieved_knowledge),
            has_grounding=bool(retrieved_knowledge),
        )

        return ContextResponse(
            intent=intent,
            entities=entities,
            context_package=context_package,
            confidence=confidence,
            retrieval_queries=retrieval_queries,
        )

    def _generate_retrieval_queries(
        self,
        original_query: str,
        intent: IntentResult,
        entities: EntityExtractionResult,
    ) -> List[str]:
        queries = [original_query]

        if entities.project_references:
            for proj in entities.project_references:
                queries.append(f"project {proj} context architecture")

        if entities.file_references:
            for f in entities.file_references:
                queries.append(f"file {f} content code")

        if entities.technology_references:
            for tech in entities.technology_references:
                queries.append(f"{tech} usage configuration")

        if intent.intent_type.value == "task":
            queries.append(f"previous task execution {original_query[:50]}")

        return list(set(queries))

    def _extract_retrieval_scores(
        self,
        retrieved_memories: Optional[str],
        retrieved_knowledge: Optional[str],
    ) -> Optional[List[float]]:
        scores = []
        if retrieved_memories:
            scores.append(0.7)
        if retrieved_knowledge:
            scores.append(0.75)
        return scores if scores else None

    def rank_and_filter_context(
        self,
        items: List[Dict[str, Any]],
        query: str,
        project_id: Optional[str] = None,
        max_items: int = 10,
    ) -> List[Dict[str, Any]]:
        ranked = self.relevance_scorer.rank_items(query, items, project_id)
        return ranked[:max_items]

    def should_compress(self, context_package: ContextPackage, threshold: float = 0.85) -> bool:
        if context_package.total_estimated_tokens == 0:
            return False
        max_tokens = self.context_builder.budget_manager.budget.max_tokens
        return context_package.total_estimated_tokens > max_tokens * threshold
