"""Unit tests for all three built-in tools."""
import pytest
from agent.tools.context import ToolContext
from agent.tools.builtin.calculator import CalculatorTool
from agent.tools.builtin.current_time import CurrentTimeTool
from agent.tools.builtin.text_tools import TextStatsTool


CTX = ToolContext()


# ──────────────────────────────────────────────
# CalculatorTool
# ──────────────────────────────────────────────

class TestCalculatorTool:
    def setup_method(self):
        self.tool = CalculatorTool()

    @pytest.mark.asyncio
    async def test_simple_addition(self):
        result = await self.tool.execute({"expression": "2 + 3"}, CTX)
        assert result.success is True
        assert result.output == 5

    @pytest.mark.asyncio
    async def test_multiplication(self):
        result = await self.tool.execute({"expression": "125 * 48"}, CTX)
        assert result.success is True
        assert result.output == 6000

    @pytest.mark.asyncio
    async def test_power(self):
        result = await self.tool.execute({"expression": "2 ** 10"}, CTX)
        assert result.success is True
        assert result.output == 1024

    @pytest.mark.asyncio
    async def test_float_division(self):
        result = await self.tool.execute({"expression": "7 / 2"}, CTX)
        assert result.success is True
        assert result.output == 3.5

    @pytest.mark.asyncio
    async def test_floor_division(self):
        result = await self.tool.execute({"expression": "7 // 2"}, CTX)
        assert result.success is True
        assert result.output == 3

    @pytest.mark.asyncio
    async def test_modulo(self):
        result = await self.tool.execute({"expression": "17 % 5"}, CTX)
        assert result.success is True
        assert result.output == 2

    @pytest.mark.asyncio
    async def test_sqrt_function(self):
        result = await self.tool.execute({"expression": "sqrt(144)"}, CTX)
        assert result.success is True
        assert result.output == 12

    @pytest.mark.asyncio
    async def test_division_by_zero(self):
        result = await self.tool.execute({"expression": "10 / 0"}, CTX)
        assert result.success is False
        assert result.error.code == "DIVISION_BY_ZERO"

    @pytest.mark.asyncio
    async def test_syntax_error(self):
        # "2 +* 2" is a genuine SyntaxError - not valid Python AST
        result = await self.tool.execute({"expression": "2 +* 2"}, CTX)
        assert result.success is False

    @pytest.mark.asyncio
    async def test_empty_expression(self):
        result = await self.tool.execute({"expression": ""}, CTX)
        assert result.success is False
        assert result.error.code == "EMPTY_EXPRESSION"

    @pytest.mark.asyncio
    async def test_schema(self):
        schema = self.tool.get_schema()
        assert schema.name == "calculator"
        assert len(schema.parameters) == 1
        assert schema.parameters[0].name == "expression"


# ──────────────────────────────────────────────
# CurrentTimeTool
# ──────────────────────────────────────────────

class TestCurrentTimeTool:
    def setup_method(self):
        self.tool = CurrentTimeTool()

    @pytest.mark.asyncio
    async def test_utc_time(self):
        result = await self.tool.execute({"timezone": "UTC"}, CTX)
        assert result.success is True
        assert "current_time" in result.output
        assert result.output["timezone"] == "UTC"

    @pytest.mark.asyncio
    async def test_india_time_iana(self):
        result = await self.tool.execute({"timezone": "Asia/Kolkata"}, CTX)
        assert result.success is True
        assert result.output["timezone"] == "Asia/Kolkata"

    @pytest.mark.asyncio
    async def test_india_alias(self):
        result = await self.tool.execute({"timezone": "india"}, CTX)
        assert result.success is True
        assert result.output["timezone"] == "Asia/Kolkata"

    @pytest.mark.asyncio
    async def test_new_york(self):
        result = await self.tool.execute({"timezone": "America/New_York"}, CTX)
        assert result.success is True
        assert "day_of_week" in result.output

    @pytest.mark.asyncio
    async def test_invalid_timezone(self):
        result = await self.tool.execute({"timezone": "Invalid/Timezone"}, CTX)
        assert result.success is False
        assert result.error.code == "TIMEZONE_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_default_utc(self):
        result = await self.tool.execute({}, CTX)
        assert result.success is True

    @pytest.mark.asyncio
    async def test_output_fields(self):
        result = await self.tool.execute({"timezone": "UTC"}, CTX)
        assert result.success is True
        output = result.output
        for key in ("timezone", "current_time", "current_date", "day_of_week", "iso_datetime", "utc_offset"):
            assert key in output


# ──────────────────────────────────────────────
# TextStatsTool
# ──────────────────────────────────────────────

class TestTextStatsTool:
    def setup_method(self):
        self.tool = TextStatsTool()

    @pytest.mark.asyncio
    async def test_word_count(self):
        result = await self.tool.execute({"text": "NOVA is an AI agent platform."}, CTX)
        assert result.success is True
        assert result.output["word_count"] == 6

    @pytest.mark.asyncio
    async def test_char_count(self):
        result = await self.tool.execute({"text": "Hello"}, CTX)
        assert result.success is True
        assert result.output["character_count"] == 5

    @pytest.mark.asyncio
    async def test_empty_text(self):
        result = await self.tool.execute({"text": ""}, CTX)
        assert result.success is True
        assert result.output["word_count"] == 0

    @pytest.mark.asyncio
    async def test_multi_line(self):
        result = await self.tool.execute({"text": "Line one.\nLine two.\nLine three."}, CTX)
        assert result.success is True
        assert result.output["line_count"] == 3

    @pytest.mark.asyncio
    async def test_sentence_count(self):
        result = await self.tool.execute({"text": "Hello world. How are you? I am fine!"}, CTX)
        assert result.success is True
        assert result.output["sentence_count"] == 3

    @pytest.mark.asyncio
    async def test_reading_time(self):
        words = " ".join(["word"] * 200)
        result = await self.tool.execute({"text": words}, CTX)
        assert result.success is True
        # 200 words at 200 wpm = 60 seconds
        assert result.output["estimated_reading_time_seconds"] == 60.0
