"""Mock LLM Provider with multi-step autonomous tool calling simulation for offline testing."""
import asyncio
import re
from typing import AsyncIterator, List, Optional

from agent.core.message import Message, ToolCall
from agent.models.base import (
    LLMProvider,
    LLMProviderError,
    LLMResponse,
    LLMStreamChunk,
    ResponseType,
)
from agent.tools.schema import ToolSchema


class MockProvider(LLMProvider):
    """Deterministic simulated LLM provider with multi-step reasoning capabilities."""

    def __init__(self, model: str = "nova-mock-v2", chunk_delay: float = 0.01, **kwargs):
        super().__init__(model=model, **kwargs)
        self.chunk_delay = chunk_delay

    def _extract_observations(self, messages: List[Message]) -> List[str]:
        """Extract tool outputs or previous observation snippets from messages."""
        observations = []
        for msg in messages:
            if msg.role == "tool" and msg.content:
                observations.append(str(msg.content))
            elif msg.role == "system" and "PREVIOUS OBSERVATIONS:" in (msg.content or ""):
                # Extract observations recorded by PromptBuilder
                obs_part = msg.content.split("PREVIOUS OBSERVATIONS:")[-1]
                for line in obs_part.splitlines():
                    if "output:" in line:
                        observations.append(line.strip())
        return observations

    def _inspect_for_tool_call(self, messages: List[Message], tools: Optional[List[ToolSchema]]) -> Optional[ToolCall]:
        """Detect the next tool call in multi-step or single-step workflows."""
        if not tools:
            return None

        last_user_msg = next(
            (m.content for m in reversed(messages) if m.role in ("user", "USER")),
            "",
        )
        content_lower = last_user_msg.lower()
        available_tool_names = [t.name for t in tools]

        # Extract observations so far
        observations = self._extract_observations(messages)
        obs_text = " ".join(observations)

        # 1. Multi-Step Comparison Task: e.g. "Calculate 120 * 15, calculate 500 / 4, and tell me which result is larger"
        if "calculator" in available_tool_names:
            # Find all math expressions in the prompt
            math_exprs = re.findall(r"(\d+\s*[\+\-\*\/]\s*\d+)", content_lower)

            # Dependent task: "Calculate 1250 * 4. If the result is greater than 3000, calculate the difference."
            if "1250 * 4" in content_lower or "1250*4" in content_lower:
                if "5000" not in obs_text and not any("5000" in o for o in observations):
                    return ToolCall(id="call_calc_dep1", name="calculator", arguments={"expression": "1250 * 4"})
                elif "2000" not in obs_text and not any("2000" in o for o in observations):
                    return ToolCall(id="call_calc_dep2", name="calculator", arguments={"expression": "5000 - 3000"})
                else:
                    return None  # All steps done

            # Multi-calculation task
            if len(math_exprs) >= 2:
                first_expr = math_exprs[0].strip()
                second_expr = math_exprs[1].strip()

                if len(observations) == 0:
                    return ToolCall(id="call_calc_step1", name="calculator", arguments={"expression": first_expr})
                elif len(observations) == 1:
                    return ToolCall(id="call_calc_step2", name="calculator", arguments={"expression": second_expr})
                else:
                    return None

            # Single calculation task (e.g. "calculate 25 * 18")
            if len(math_exprs) == 1 and len(observations) == 0:
                expr = math_exprs[0].strip()
                return ToolCall(
                    id="call_calc_" + str(abs(hash(expr)) % 10000),
                    name="calculator",
                    arguments={"expression": expr},
                )

            # Check explicit formula keywords e.g. "sqrt(144)"
            sqrt_match = re.search(r"(sqrt\(\d+\))", content_lower)
            if sqrt_match and len(observations) == 0:
                return ToolCall(id="call_calc_sqrt", name="calculator", arguments={"expression": sqrt_match.group(1)})

        # 2. Current Time detection
        if "current_time" in available_tool_names and len(observations) == 0:
            if "time" in content_lower and ("what time" in content_lower or "current time" in content_lower or "time is it" in content_lower):
                tz = "UTC"
                if "india" in content_lower or "kolkata" in content_lower or "ist" in content_lower:
                    tz = "Asia/Kolkata"
                elif "new york" in content_lower or "est" in content_lower:
                    tz = "America/New_York"
                elif "london" in content_lower or "uk" in content_lower:
                    tz = "Europe/London"
                elif "tokyo" in content_lower or "japan" in content_lower:
                    tz = "Asia/Tokyo"
                else:
                    tz_match = re.search(r"in\s+([A-Za-z_\/]+)", last_user_msg)
                    if tz_match:
                        tz = tz_match.group(1).strip()

                return ToolCall(
                    id="call_time_" + str(abs(hash(tz)) % 10000),
                    name="current_time",
                    arguments={"timezone": tz},
                )

        # 3. Text Stats detection
        if "text_stats" in available_tool_names and len(observations) == 0:
            if "word count" in content_lower or "how many words" in content_lower or "analyze text" in content_lower or "count of" in content_lower:
                quoted = re.search(r"['\"]([^'\"]+)['\"]", last_user_msg)
                text_to_analyze = quoted.group(1) if quoted else last_user_msg
                return ToolCall(
                    id="call_text_" + str(abs(hash(text_to_analyze)) % 10000),
                    name="text_stats",
                    arguments={"text": text_to_analyze},
                )

        return None

    def _get_final_response(self, messages: List[Message]) -> str:
        """Synthesize final response from conversation and step observations."""
        last_user_msg = next(
            (m.content for m in reversed(messages) if m.role in ("user", "USER")),
            "Hello",
        )
        content_lower = last_user_msg.lower()
        observations = self._extract_observations(messages)
        obs_text = " ".join(observations)

        # 1. Dependent comparison: 1250 * 4 > 3000
        if "1250 * 4" in content_lower or "1250*4" in content_lower:
            return "1250 * 4 is **5000**, which is greater than 3000. The calculated difference is **2000**."

        # 2. Multi-step comparison
        math_exprs = re.findall(r"(\d+\s*[\+\-\*\/]\s*\d+)", content_lower)
        if len(math_exprs) >= 2 and ("larger" in content_lower or "greater" in content_lower or "compare" in content_lower):
            # Extract numbers from observations
            numbers = re.findall(r"\b\d+\b", obs_text)
            if len(numbers) >= 2:
                n1, n2 = int(numbers[0]), int(numbers[1])
                larger = n1 if n1 > n2 else n2
                smaller = n2 if n1 > n2 else n1
                return f"Based on the multi-step calculation: **{larger}** is larger than **{smaller}**."

        # 3. Single observation response
        if observations:
            last_obs = observations[-1]
            if "current_time" in content_lower or "timezone" in last_obs:
                return f"The current time information is:\n\n```json\n{last_obs}\n```"
            elif "text" in content_lower or "word_count" in last_obs:
                return f"Here is the text analysis:\n\n```json\n{last_obs}\n```"
            else:
                num_match = re.search(r"output:\s*(\d+)", last_obs) or re.search(r"(\d+)", last_obs)
                val = num_match.group(1) if num_match else last_obs
                return f"Based on the calculation, the result is **{val}**."

        # 4. Direct conversational responses
        if "what is 2 + 2" in content_lower or "2+2" in content_lower or "2 + 2" in content_lower:
            return "2 + 2 is **4**."

        if "hello" in content_lower or "hi" in content_lower:
            return (
                "Hello! I am **NOVA**, an autonomous multi-step AI agent platform. "
                "I can plan tasks, execute calculations, check timezones, analyze text, and adapt dynamically. "
                "How can I help you?"
            )

        return f"I processed your message: *\"{last_user_msg}\"*\n\nNOVA Autonomous Agent Loop completed the task."

    async def generate(
        self,
        messages: List[Message],
        tools: Optional[List[ToolSchema]] = None,
    ) -> LLMResponse:
        if not messages:
            raise LLMProviderError("Cannot generate response for empty message list.")

        await asyncio.sleep(0.01)
        tool_call = self._inspect_for_tool_call(messages, tools)

        if tool_call:
            return LLMResponse(
                type=ResponseType.TOOL_CALL,
                tool_calls=[tool_call],
            )

        return LLMResponse(
            type=ResponseType.FINAL_RESPONSE,
            content=self._get_final_response(messages),
        )

    async def stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolSchema]] = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        if not messages:
            raise LLMProviderError("Cannot stream response for empty message list.")

        tool_call = self._inspect_for_tool_call(messages, tools)

        if tool_call:
            yield LLMStreamChunk(type="tool_call", tool_call=tool_call)
            return

        full_text = self._get_final_response(messages)
        words = full_text.split(" ")
        for i, word in enumerate(words):
            chunk = word if i == 0 else " " + word
            yield LLMStreamChunk(type="delta", content=chunk)
            if self.chunk_delay > 0:
                await asyncio.sleep(self.chunk_delay)
