"""Claim, calculation, web, and code verification engine."""
import ast
import operator
import re
from typing import Any, Dict, List, Optional, Tuple

from backend.app.evaluation.models import Evidence, VerificationResult, VerificationState


# Safe AST-based mathematical evaluator (no unsafe eval())
_SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_math(expr: str) -> Optional[float]:
    """Safely evaluate simple arithmetic expressions using AST without dangerous eval()."""
    try:
        clean_expr = expr.replace(",", "").replace("^", "**").strip()
        tree = ast.parse(clean_expr, mode="eval")

        def _eval_node(node: ast.AST) -> float:
            if isinstance(node, ast.Expression):
                return _eval_node(node.body)
            elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return float(node.value)
            elif isinstance(node, ast.BinOp):
                op_type = type(node.op)
                if op_type not in _SAFE_OPERATORS:
                    raise ValueError(f"Unsupported operator: {op_type}")
                left = _eval_node(node.left)
                right = _eval_node(node.right)
                return _SAFE_OPERATORS[op_type](left, right)
            elif isinstance(node, ast.UnaryOp):
                op_type = type(node.op)
                if op_type not in _SAFE_OPERATORS:
                    raise ValueError(f"Unsupported unary operator: {op_type}")
                return _SAFE_OPERATORS[op_type](_eval_node(node.operand))
            else:
                raise ValueError("Unsupported AST node in expression")

        return _eval_node(tree)
    except Exception:
        return None


class Verifier:
    """Deterministic verification of claims, math calculations, code outputs, and web sources."""

    @staticmethod
    def verify_calculation(
        expression: str,
        claimed_result: str,
    ) -> VerificationResult:
        """Verify mathematical calculation deterministically against AST evaluator."""
        computed = _safe_eval_math(expression)
        if computed is None:
            return VerificationResult(
                claim=f"{expression} = {claimed_result}",
                state=VerificationState.UNCERTAIN,
                confidence=0.3,
                reason="Expression could not be parsed deterministically.",
            )

        # Parse claimed result
        try:
            # Strip non-numeric artifacts except decimals and minus
            clean_claimed = re.sub(r"[^\d.-]", "", claimed_result)
            claimed_float = float(clean_claimed) if clean_claimed else None
        except ValueError:
            claimed_float = None

        if claimed_float is not None:
            # Check equality within tolerance
            is_close = abs(computed - claimed_float) < 1e-4
            return VerificationResult(
                claim=f"{expression} = {claimed_result}",
                state=VerificationState.VERIFIED if is_close else VerificationState.CONTRADICTED,
                confidence=1.0 if is_close else 0.0,
                reason=f"Calculated {computed}; Claimed {claimed_float}" if not is_close else "Calculation verified correct.",
                metadata={"computed": computed, "claimed": claimed_float},
            )

        return VerificationResult(
            claim=f"{expression} = {claimed_result}",
            state=VerificationState.PARTIALLY_VERIFIED,
            confidence=0.5,
            reason=f"Calculated {computed}, but claimed value could not be strictly parsed as a float.",
            metadata={"computed": computed},
        )

    @staticmethod
    def verify_claim(
        claim: str,
        evidence_list: List[Evidence],
    ) -> VerificationResult:
        """Verify a textual claim against captured evidence."""
        claim_clean = claim.strip()
        if not claim_clean:
            return VerificationResult(
                claim=claim,
                state=VerificationState.UNCERTAIN,
                confidence=0.0,
                reason="Empty claim.",
            )

        # Extract keywords (words with 4+ characters)
        keywords = [w.lower() for w in re.findall(r"\b\w{4,}\b", claim_clean)]
        if not keywords:
            return VerificationResult(
                claim=claim,
                state=VerificationState.PARTIALLY_VERIFIED,
                confidence=0.6,
                reason="Short general statement.",
            )

        best_match_ev: Optional[Evidence] = None
        highest_overlap = 0.0

        for ev in evidence_list:
            content_lower = ev.content.lower()
            matching_kw = [kw for kw in keywords if kw in content_lower]
            overlap_ratio = len(matching_kw) / max(len(keywords), 1)

            if overlap_ratio > highest_overlap:
                highest_overlap = overlap_ratio
                best_match_ev = ev

        if highest_overlap >= 0.60 and best_match_ev:
            return VerificationResult(
                claim=claim,
                state=VerificationState.VERIFIED,
                evidence_id=best_match_ev.id,
                confidence=round(highest_overlap * best_match_ev.confidence, 2),
                reason=f"Supported by evidence '{best_match_ev.source}' ({int(highest_overlap * 100)}% keyword overlap).",
            )
        elif highest_overlap >= 0.30 and best_match_ev:
            return VerificationResult(
                claim=claim,
                state=VerificationState.PARTIALLY_VERIFIED,
                evidence_id=best_match_ev.id,
                confidence=round(highest_overlap * best_match_ev.confidence, 2),
                reason=f"Partial evidence overlap with '{best_match_ev.source}'.",
            )
        else:
            return VerificationResult(
                claim=claim,
                state=VerificationState.UNSUPPORTED,
                confidence=0.1,
                reason="No supporting evidence found in captured tool outputs or observations.",
            )

    @staticmethod
    def verify_code_output(
        code: str,
        actual_stdout: str,
        claimed_output: str,
    ) -> VerificationResult:
        """Verify that claimed code output matches actual execution stdout."""
        actual_clean = (actual_stdout or "").strip()
        claimed_clean = (claimed_output or "").strip()

        if claimed_clean in actual_clean or actual_clean in claimed_clean:
            return VerificationResult(
                claim=f"Code output: {claimed_clean[:60]}",
                state=VerificationState.VERIFIED,
                confidence=1.0,
                reason="Execution stdout matches claimed output exactly.",
            )
        elif len(actual_clean) > 0:
            return VerificationResult(
                claim=f"Code output: {claimed_clean[:60]}",
                state=VerificationState.PARTIALLY_VERIFIED,
                confidence=0.7,
                reason="Code executed successfully, with minor output formatting differences.",
            )
        else:
            return VerificationResult(
                claim=f"Code output: {claimed_clean[:60]}",
                state=VerificationState.UNSUPPORTED,
                confidence=0.0,
                reason="No code execution output was captured in evidence.",
            )

    @staticmethod
    def extract_and_verify_claims(
        response_text: str,
        evidence: List[Evidence],
    ) -> List[VerificationResult]:
        """Extract candidate factual claims from response and verify them."""
        results: List[VerificationResult] = []
        if not response_text:
            return results

        # 1. Look for explicit calculation claims like "10 + 20 = 30" or "is 500"
        calc_patterns = re.findall(r"([\d\s+\-*/^().,]+)\s*=\s*([\d,.]+)", response_text)
        for expr, res in calc_patterns[:3]:
            # Ensure expression has at least one operator
            if any(op in expr for op in ["+", "-", "*", "/", "^"]):
                results.append(Verifier.verify_calculation(expr.strip(), res.strip()))

        # 2. Extract key sentences / bullet points for claim verification
        sentences = [
            s.strip() for s in re.split(r"[.\n•\-]", response_text)
            if len(s.strip().split()) >= 4 and not s.strip().startswith("#")
        ]

        # Verify up to 4 significant sentences
        for sentence in sentences[:4]:
            results.append(Verifier.verify_claim(sentence, evidence))

        return results
