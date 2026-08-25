"""EvaluationService coordinating the full verification and self-critique pipeline."""
import logging
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import Settings, get_settings
from backend.app.db.repositories.evaluation_repo import EvaluationRepository
from backend.app.evaluation.consistency import ConsistencyChecker
from backend.app.evaluation.critic import Critic
from backend.app.evaluation.evaluator import TaskEvaluator
from backend.app.evaluation.evidence import EvidenceCollector
from backend.app.evaluation.models import (
    EvaluationLevel,
    EvaluationResult,
    EvaluationStatus,
    QualityScore,
)
from backend.app.evaluation.policies import AdaptiveEvaluationRouter, EvaluationPolicy
from backend.app.evaluation.reflection import ReflectionEngine
from backend.app.evaluation.retry import RetryController
from backend.app.evaluation.scoring import QualityScorer
from backend.app.evaluation.validator import ArtifactValidator
from backend.app.evaluation.verifier import Verifier

logger = logging.getLogger("nova.evaluation")


class EvaluationService:
    """End-to-end evaluation, verification, reflection, and persistence coordinator."""

    def __init__(
        self,
        session: Optional[AsyncSession] = None,
        settings: Optional[Settings] = None,
    ):
        self.session = session
        self.settings = settings or get_settings()
        self.repo = EvaluationRepository(session) if session else None
        self.retry_controller = RetryController(
            max_agent_retries=self.settings.MAX_AGENT_RETRIES,
            max_reflection_cycles=self.settings.MAX_REFLECTION_CYCLES,
        )
        self.reflection_engine = ReflectionEngine(self.retry_controller)
        self.policy = EvaluationPolicy(
            min_quality_score=self.settings.MIN_QUALITY_GATE_SCORE,
            max_retries=self.settings.MAX_AGENT_RETRIES,
        )

    async def evaluate_task(
        self,
        task_id: str,
        user_goal: str,
        candidate_response: str,
        plan: Optional[Dict[str, Any]] = None,
        observations: Optional[List[Dict[str, Any]]] = None,
        artifacts: Optional[List[Dict[str, Any]]] = None,
        current_attempt: int = 1,
    ) -> EvaluationResult:
        """Run the comprehensive self-evaluation and verification pipeline for an agent task."""
        logger.info(f"Starting self-evaluation for task_id={task_id} (attempt {current_attempt})")
        obs_list = observations or []
        art_list = artifacts or []

        # 1. Route evaluation level
        eval_level = AdaptiveEvaluationRouter.route_task(
            user_goal=user_goal,
            plan=plan,
            tool_count=len(obs_list),
            has_code_execution=any(o.get("tool_name") in ("run_python_code", "execute_code") for o in obs_list),
            has_file_ops=bool(art_list),
        )

        # 2. Collect Evidence
        collector = EvidenceCollector()
        collector.populate_from_observations(obs_list)

        # Ingest artifacts into evidence & validate files on disk
        for art in art_list:
            filepath = art.get("path") or art.get("storage_path", "")
            filename = art.get("filename", "output")
            size = art.get("size_bytes", 0)
            mime = art.get("mime_type", "application/octet-stream")
            if filepath:
                collector.add_generated_file(filename, filepath, size, mime)
                # Verify file on disk
                file_verif = ArtifactValidator.validate_file_on_disk(filepath)
                if file_verif.state.value != "verified":
                    collector.add_tool_result(
                        tool_name="artifact_validation",
                        arguments={"path": filepath},
                        output=file_verif.reason,
                        success=False,
                    )

        evidence_list = collector.evidence_list

        # 3. Extract and check requirements
        requirements = TaskEvaluator.extract_requirements(user_goal, plan)
        requirements = TaskEvaluator.evaluate_requirements(requirements, candidate_response, evidence_list, obs_list)

        # 4. Verify claims and arithmetic
        verifications = Verifier.extract_and_verify_claims(candidate_response, evidence_list)

        # 5. Critique output and detect issues
        issues = Critic.critique(candidate_response, evidence_list, requirements, obs_list)

        # 6. Check consistency & contradictions
        consistency_issues = ConsistencyChecker.check_consistency(candidate_response, evidence_list, verifications)
        issues.extend(consistency_issues)

        # 7. Multi-dimensional quality scoring
        scores = QualityScorer.calculate_scores(
            requirements=requirements,
            evidence=evidence_list,
            issues=issues,
            verifications=verifications,
            candidate_response=candidate_response,
        )

        # 8. Determine overall status and reflection
        reflection = self.reflection_engine.reflect(issues, scores, current_attempt)
        status = reflection.status

        # If quality score is above threshold and no critical/high issues, pass
        if scores.overall_score >= self.policy.min_quality_score and not any(i.severity in ("critical", "high") for i in issues):
            status = EvaluationStatus.PASS

        result = EvaluationResult(
            status=status,
            score=scores,
            evaluation_level=eval_level,
            requirements=requirements,
            evidence=evidence_list,
            issues=issues,
            verifications=verifications,
            reflection=reflection,
            recommended_action="approve" if status == EvaluationStatus.PASS else ("retry" if reflection.can_retry else "fallback"),
            user_visible_explanation=reflection.user_visible_summary,
        )

        # 9. Persist to database if repository is available
        if self.repo and task_id:
            try:
                db_eval = await self.repo.create_evaluation(
                    agent_task_id=task_id,
                    status=result.status.value,
                    quality_score=result.score.overall_score,
                    evaluation_type=result.evaluation_level.value,
                    dimension_scores=result.score.to_dict(),
                    summary=result.user_visible_explanation,
                    evaluation_id=result.evaluation_id,
                )

                # Persist issues
                for issue in result.issues:
                    await self.repo.add_issue(
                        evaluation_id=db_eval.id,
                        issue_type=issue.issue_type,
                        severity=issue.severity,
                        description=issue.description,
                        evidence_ref=issue.evidence_id,
                        resolved=issue.resolved,
                    )

                # Persist verifications
                for v in result.verifications:
                    await self.repo.add_verification_result(
                        evaluation_id=db_eval.id,
                        claim=v.claim,
                        verification_state=v.state.value,
                        confidence=v.confidence,
                        evidence_id=v.evidence_id,
                        reason=v.reason,
                    )

                # If reflection triggered a retry, persist attempt
                if status != EvaluationStatus.PASS and reflection.can_retry:
                    await self.repo.add_retry_attempt(
                        agent_task_id=task_id,
                        attempt_number=current_attempt,
                        failure_type=reflection.failure_type.value,
                        recovery_action=reflection.recommended_action,
                        result="retrying",
                        notes=reflection.problem_summary,
                    )

            except Exception as e:
                logger.warning(f"Failed to persist evaluation record for task {task_id}: {e}")

        logger.info(f"Completed evaluation for task {task_id}: status={status.value}, score={scores.overall_score:.2f}")
        return result
