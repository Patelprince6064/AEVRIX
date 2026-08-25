"""Evidence collection and provenance tracking for agent self-evaluation."""
import json
from typing import Any, Dict, List, Optional

from backend.app.evaluation.models import Evidence, EvidenceType


class EvidenceCollector:
    """Collects, standardizes, and indexes all evidence produced during an agent task."""

    def __init__(self):
        self._evidence: List[Evidence] = []

    @property
    def evidence_list(self) -> List[Evidence]:
        return list(self._evidence)

    def add_tool_result(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        output: Any,
        success: bool = True,
        duration_ms: float = 0.0,
    ) -> Evidence:
        """Standardize a tool execution output into an auditable Evidence item."""
        content_str = json.dumps(output, ensure_ascii=False) if isinstance(output, (dict, list)) else str(output or "")
        ev = Evidence(
            evidence_type=EvidenceType.TOOL_RESULT,
            source=f"tool:{tool_name}",
            content=content_str,
            confidence=0.95 if success else 0.2,
            metadata={
                "tool_name": tool_name,
                "arguments": arguments,
                "success": success,
                "duration_ms": duration_ms,
            },
        )
        self._evidence.append(ev)
        return ev

    def add_web_source(
        self,
        url: str,
        title: str,
        content_snippet: str,
        source_type: str = "webpage",
    ) -> Evidence:
        """Record web content or search result as evidence."""
        ev = Evidence(
            evidence_type=EvidenceType.WEB_SOURCE,
            source=url,
            content=f"Title: {title}\nURL: {url}\nSnippet: {content_snippet}",
            location=url,
            confidence=0.85,
            metadata={"title": title, "url": url, "source_type": source_type},
        )
        self._evidence.append(ev)
        return ev

    def add_code_execution_output(
        self,
        code: str,
        stdout: str,
        stderr: str,
        exit_code: int = 0,
    ) -> Evidence:
        """Record Python code execution stdout/stderr as deterministic evidence."""
        success = (exit_code == 0)
        ev = Evidence(
            evidence_type=EvidenceType.CODE_OUTPUT,
            source="python_sandbox",
            content=stdout if success else f"ERROR (exit code {exit_code}): {stderr}\nOutput: {stdout}",
            confidence=1.0 if success else 0.1,
            metadata={
                "code": code,
                "stdout": stdout,
                "stderr": stderr,
                "exit_code": exit_code,
                "success": success,
            },
        )
        self._evidence.append(ev)
        return ev

    def add_generated_file(
        self,
        filename: str,
        path: str,
        size_bytes: int,
        mime_type: str = "application/octet-stream",
    ) -> Evidence:
        """Record created artifact / generated file as evidence."""
        ev = Evidence(
            evidence_type=EvidenceType.FILE,
            source=f"file:{filename}",
            content=f"File generated: {filename} (Size: {size_bytes} bytes, Type: {mime_type})",
            location=path,
            confidence=1.0,
            metadata={
                "filename": filename,
                "path": path,
                "size_bytes": size_bytes,
                "mime_type": mime_type,
            },
        )
        self._evidence.append(ev)
        return ev

    def add_calculation_result(
        self,
        expression: str,
        result: Any,
        is_verified: bool = True,
    ) -> Evidence:
        """Record mathematical calculation verification evidence."""
        ev = Evidence(
            evidence_type=EvidenceType.CALCULATION,
            source="math_evaluator",
            content=f"Expression: {expression} = {result}",
            confidence=1.0 if is_verified else 0.0,
            metadata={"expression": expression, "result": result, "verified": is_verified},
        )
        self._evidence.append(ev)
        return ev

    def populate_from_observations(self, observations: List[Dict[str, Any]]) -> None:
        """Helper to batch ingest observations recorded by the execution loop."""
        for obs in observations:
            obs_type = obs.get("observation_type") or obs.get("type", "tool_result")
            tool_name = obs.get("tool_name", "unknown")
            output = obs.get("output")
            success = obs.get("success", True)

            if tool_name in ("run_python_code", "execute_code") and isinstance(output, dict):
                self.add_code_execution_output(
                    code=output.get("code", ""),
                    stdout=output.get("stdout", ""),
                    stderr=output.get("stderr", ""),
                    exit_code=output.get("exit_code", 0),
                )
            elif tool_name == "web_search" and isinstance(output, dict):
                results = output.get("results", [])
                for r in results:
                    if isinstance(r, dict):
                        self.add_web_source(
                            url=r.get("url", ""),
                            title=r.get("title", ""),
                            content_snippet=r.get("snippet", ""),
                            source_type="search_result",
                        )
            else:
                self.add_tool_result(
                    tool_name=tool_name,
                    arguments=obs.get("arguments", {}),
                    output=output,
                    success=success,
                )

    def find_by_type(self, evidence_type: EvidenceType) -> List[Evidence]:
        """Find evidence items matching a specific EvidenceType."""
        return [e for e in self._evidence if e.evidence_type == evidence_type]

    def find_by_source_substring(self, term: str) -> List[Evidence]:
        """Find evidence items containing a term in source or content."""
        term_lower = term.lower()
        return [
            e for e in self._evidence
            if term_lower in e.source.lower() or term_lower in e.content.lower()
        ]
