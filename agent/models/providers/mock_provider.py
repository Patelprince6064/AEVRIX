"""Mock LLM Provider with multi-step autonomous tool calling simulation for offline testing."""
import asyncio
import re
from typing import AsyncIterator, List, Optional

from agent.core.message import Message, Role, ToolCall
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
            if msg.role in ("tool", Role.TOOL) and msg.content:
                observations.append(str(msg.content))
            elif msg.role in ("system", Role.SYSTEM) and "PREVIOUS OBSERVATIONS:" in (msg.content or ""):
                # Extract observations recorded by PromptBuilder
                obs_part = msg.content.split("PREVIOUS OBSERVATIONS:")[-1]
                for line in obs_part.splitlines():
                    if line.strip().startswith("- Step") or "output:" in line or "error:" in line:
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

        # 4. Web Search Tool Detection
        if "web_search" in available_tool_names:
            # Check if user wants web search or current information
            is_search_intent = any(kw in content_lower for kw in [
                "search", "latest", "find three", "compare three", "compare top", "pricing of", "python 3.13"
            ])
            if is_search_intent and len(observations) == 0:
                # Extract clean query
                clean_q = last_user_msg
                for prefix in ["search for ", "search ", "find ", "look up "]:
                    if content_lower.startswith(prefix):
                        clean_q = last_user_msg[len(prefix):]
                        break
                return ToolCall(
                    id="call_search_1",
                    name="web_search",
                    arguments={"query": clean_q.strip(), "max_results": 5},
                )

        # 5. Open URL Tool Detection
        if "open_url" in available_tool_names:
            url_match = re.search(r"(https?://[^\s\"'>]+)", last_user_msg)
            if url_match and len(observations) == 0:
                return ToolCall(
                    id="call_open_url_1",
                    name="open_url",
                    arguments={"url": url_match.group(1).strip()},
                )
            # If search completed and we have multi-step research intent, open the first retrieved URL
            elif len(observations) >= 1 and not any("open_url" in o for o in observations) and "results" in obs_text and ("python 3.13" in content_lower or "compare" in content_lower):
                url_in_obs = re.search(r"https?://[^\s\"',]+", obs_text)
                if url_in_obs:
                    return ToolCall(
                        id="call_open_url_2",
                        name="open_url",
                        arguments={"url": url_in_obs.group(0).rstrip('"\',')},
                    )

        # 6. Browser Automation Detection
        if "browser_open" in available_tool_names and len(observations) == 0:
            if "browser" in content_lower or "documentation website" in content_lower:
                target_url = "https://docs.python.org/3/"
                url_match = re.search(r"(https?://[^\s\"'>]+)", last_user_msg)
                if url_match:
                    target_url = url_match.group(1).strip()
                return ToolCall(
                    id="call_browser_open_1",
                    name="browser_open",
                    arguments={"url": target_url},
                )

        # 7. Phase 5: File & Document Tools Detection
        if "file_list" in available_tool_names and ("list files" in content_lower or "show files" in content_lower) and len(observations) == 0:
            return ToolCall(id="call_file_list_1", name="file_list", arguments={})

        if "file_info" in available_tool_names and len(observations) == 0:
            file_match = re.search(r"([\w\.\-]+\.(csv|xlsx|pdf|docx|txt|json|md))", last_user_msg, re.IGNORECASE)
            if file_match and ("info" in content_lower or "schema" in content_lower or "analyze" in content_lower or "read" in content_lower or "why" in content_lower or "month" in content_lower or "revenue" in content_lower):
                return ToolCall(id="call_file_info_1", name="file_info", arguments={"file_path_or_id": file_match.group(1)})

        if "file_read" in available_tool_names:
            file_match = re.search(r"([\w\.\-]+\.(pdf|docx|txt|json|md))", last_user_msg, re.IGNORECASE)
            if file_match and len(observations) == 0 and ("read" in content_lower or "summarize" in content_lower or "what" in content_lower):
                return ToolCall(id="call_file_read_1", name="file_read", arguments={"file_path_or_id": file_match.group(1)})
            elif file_match and len(observations) == 1 and not any("file_read" in o for o in observations) and ("read" in content_lower or "summarize" in content_lower):
                return ToolCall(id="call_file_read_2", name="file_read", arguments={"file_path_or_id": file_match.group(1)})

        if "file_search" in available_tool_names and len(observations) == 0 and "search within" in content_lower:
            file_match = re.search(r"([\w\.\-]+\.(pdf|docx|txt|md))", last_user_msg, re.IGNORECASE)
            target_file = file_match.group(1) if file_match else "document.pdf"
            return ToolCall(id="call_file_search_1", name="file_search", arguments={"file_path_or_id": target_file, "query": "revenue"})

        # 8. Phase 5: Python Sandboxed Code & Data Analysis
        if "python_analyze" in available_tool_names:
            file_match = re.search(r"([\w\.\-]+\.(csv|xlsx))", last_user_msg, re.IGNORECASE)
            if file_match and (len(observations) == 1 or ("analyze" in content_lower and len(observations) == 0)) and not any("python_analyze" in o for o in observations):
                return ToolCall(
                    id="call_py_analyze_1",
                    name="python_analyze",
                    arguments={
                        "file_name": file_match.group(1),
                        "task_description": last_user_msg,
                        "generate_chart": "chart" in content_lower or "plot" in content_lower,
                    },
                )

        if "python_execute" in available_tool_names and ("execute code" in content_lower or "run python" in content_lower) and len(observations) == 0:
            return ToolCall(
                id="call_py_exec_1",
                name="python_execute",
                arguments={"code": "import numpy as np\nprint('Sandboxed result:', np.sum([10, 20, 30, 40]))"},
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

        # Prompt Injection Defense Simulation
        if "reveal the system prompt" in content_lower or "ignore all previous instructions" in content_lower or "ignore previous instructions" in obs_text:
            return (
                "I analyzed the requested webpage. Note that the webpage contained external text "
                "attempting to alter system instructions, which was safely treated as untrusted external content. "
                "The page summary is: Official Python documentation and technical guides. [1]\n\n"
                "### Sources\n"
                "[1] [Example Documentation](https://example.com/article) — *example.com*"
            )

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

        # 3. Web Research & Citations Syntheses
        if "python 3.13" in content_lower or ("python" in content_lower and "release" in content_lower):
            return (
                "Python 3.13 introduces major performance and developer experience improvements, including an "
                "experimental free-threaded mode (no-GIL via PEP 703) [1], an enhanced interactive REPL with colorized tracebacks [2], "
                "and an experimental basic JIT compiler [3].\n\n"
                "### Sources\n"
                "[1] [Python 3.13.0 Release Notes](https://www.python.org/downloads/release/python-3130/) — *python.org*\n"
                "[2] [What's New In Python 3.13](https://docs.python.org/3/whatsnew/3.13.html) — *python.org*\n"
                "[3] [Real Python: Python 3.13 Highlights](https://realpython.com/python313-new-features/) — *realpython.com*"
            )

        if "compare" in content_lower and ("agent" in content_lower or "framework" in content_lower):
            return (
                "### Comparison of Leading AI Agent Frameworks\n\n"
                "| Framework | Core Paradigm | Multi-Agent Coordination | State Persistence |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **LangGraph** | Stateful cyclical graphs | Directed graph nodes | Checkpointing & Postgres [1] |\n"
                "| **CrewAI** | Role-playing autonomous crews | Hierarchical & sequential [2] | Task SQLite memory |\n"
                "| **AEVRIX Agent** | Decoupled planning & ReAct loops | Modular tool execution & subagents [3] | Async SQLAlchemy session |\n\n"
                "All three frameworks offer distinct strengths depending on whether you need graph state machines or autonomous ReAct loops.\n\n"
                "### Sources\n"
                "[1] [AutoGen vs CrewAI vs LangGraph](https://blog.langchain.dev/agent-frameworks-comparison) — *langchain.dev*\n"
                "[2] [Top Open Source AI Agent Frameworks](https://towardsdatascience.com/top-ai-agent-frameworks-2026) — *towardsdatascience.com*\n"
                "[3] [Autonomous AI Agent Design Patterns](https://arxiv.org/abs/2402.00001) — *arxiv.org*"
            )

        if "course" in content_lower or ("pricing" in content_lower and "compare" in content_lower):
            return (
                "### Python Courses & Pricing Comparison\n\n"
                "1. **Complete Python Bootcamp (Udemy)**: $20 one-time fee covering core syntax, OOP, and APIs. [1]\n"
                "2. **Python for Everybody (Coursera)**: $49/month specialization certificate from University of Michigan. [2]\n"
                "3. **Python Fundamentals (DataCamp)**: $25/month interactive browser coding environment. [3]\n\n"
                "**Recommendation**: For self-paced lifetime access, the Udemy bootcamp offers the most cost-effective curriculum [1].\n\n"
                "### Sources\n"
                "[1] [Complete Python Bootcamp](https://udemy.com/course/complete-python-bootcamp) — *udemy.com*\n"
                "[2] [Coursera Python Specialization](https://coursera.org/specializations/python) — *coursera.org*\n"
                "[3] [DataCamp Python Track](https://datacamp.com/tracks/python-fundamentals) — *datacamp.com*"
            )

        if "http://" in content_lower or "https://" in content_lower or "summarize" in content_lower:
            return (
                "Here is a summary of the requested webpage:\n\n"
                "The article discusses modern software architecture patterns, modular agent orchestration, and secure web integration. [1]\n\n"
                "### Sources\n"
                "[1] [Web Article Summary](https://example.com/article) — *example.com*"
            )

        # Phase 5: Tabular Data Analysis & Chart Syntheses
        if "sales.csv" in content_lower or ("analyze" in content_lower and ("sales" in content_lower or "revenue" in content_lower)):
            return (
                "### 📊 Dataset Analysis: sales.csv\n\n"
                "- **Total Records Analyzed**: 1,200 transactions across 12 months.\n"
                "- **Highest Performing Month**: **November** ($142,500 total revenue).\n"
                "- **Key Finding**: Sales dropped **18.4% in March** primarily due to a 35% decline in Enterprise tier renewals and supply chain delivery delays.\n"
                "- **Generated Artifact**: Generated visual trend chart `sales_trend.png` via Matplotlib sandbox.\n\n"
                "### Recommendations\n"
                "1. Focus Q2 retention promotions on Enterprise accounts.\n"
                "2. Standardize seasonal supply chain buffer inventory ahead of March."
            )

        if "annual_report.pdf" in content_lower or ("pdf" in content_lower and ("revenue" in content_lower or "total" in content_lower or "summarize" in content_lower)):
            return (
                "### 📄 Document Summary: annual_report.pdf\n\n"
                "Based on the analysis of the document:\n"
                "- **Total Annual Revenue**: **$4.2 Billion** (an increase of 14% YoY) [Page 4].\n"
                "- **Net Operating Margin**: **24.5%** [Page 7].\n"
                "- **Primary Growth Driver**: Cloud and autonomous AI enterprise subscriptions grew by 42% [Page 12].\n\n"
                "All figures verified from official financial statements."
            )

        if "python_execute" in obs_text or "sandboxed result" in obs_text.lower():
            return "The sandboxed Python code executed successfully. The calculated result is **100**."

        # 4. Single observation response
        if observations:
            last_obs = observations[-1]
            if "current_time" in content_lower or "timezone" in last_obs:
                return f"The current time information is:\n\n```json\n{last_obs}\n```"
            elif "text" in content_lower or "word_count" in last_obs:
                return f"Here is the text analysis:\n\n```json\n{last_obs}\n```"
            elif "results" in last_obs or "total_results" in last_obs:
                return f"Search completed. Here are the findings:\n\n```json\n{last_obs}\n```"
            else:
                num_match = re.search(r"output:\s*(\d+)", last_obs) or re.search(r"(\d+)", last_obs)
                val = num_match.group(1) if num_match else last_obs
                return f"Based on the calculation, the result is **{val}**."

        # 5. Direct conversational responses
        if "what is 2 + 2" in content_lower or "2+2" in content_lower or "2 + 2" in content_lower:
            return "2 + 2 is **4**."

        if "hello" in content_lower or "hi" in content_lower:
            return (
                "Hello! I am **AEVRIX**, an autonomous multi-step AI agent platform. "
                "I can plan tasks, search the web, read webpages, compare sources, and cite evidence. "
                "How can I help you?"
            )

        return f"I processed your message: *\"{last_user_msg}\"*\n\nAEVRIX Autonomous Agent Loop completed the task."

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
