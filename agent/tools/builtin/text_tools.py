"""Text Statistics and utility tool."""
import re
from typing import Any, Dict

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class TextStatsTool(BaseTool):
    """Tool for analyzing text metrics such as word count, character count, and line count."""

    name = "text_stats"
    description = "Analyze text string to count words, characters, sentences, lines, and reading time."
    permission_level = PermissionLevel.SAFE
    category = "utility"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="text",
                    type="string",
                    description="The text content to analyze.",
                    required=True,
                )
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        text = arguments.get("text", "")
        if not isinstance(text, str):
            text = str(text)

        # Calculations
        char_count = len(text)
        char_count_no_spaces = len(re.sub(r"\s+", "", text))
        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)
        lines = text.splitlines()
        line_count = len(lines) if text else 0
        sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
        sentence_count = len(sentences)

        # Average reading speed ~200 wpm
        reading_time_sec = round((word_count / 200.0) * 60, 1)

        output = {
            "character_count": char_count,
            "character_count_no_spaces": char_count_no_spaces,
            "word_count": word_count,
            "line_count": line_count,
            "sentence_count": sentence_count,
            "estimated_reading_time_seconds": reading_time_sec,
        }

        return ToolResult.ok(
            tool_name=self.name,
            output=output,
            metadata={"sample_preview": text[:50] + ("..." if len(text) > 50 else "")},
        )
