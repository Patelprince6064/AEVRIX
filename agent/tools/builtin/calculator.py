"""Safe mathematical calculator tool using AST parsing."""
import ast
import math
import operator
from typing import Any, Dict

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema

# Supported safe operators
SAFE_OPERATORS = {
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

# Supported safe math functions
SAFE_FUNCTIONS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "log": math.log,
    "log10": math.log10,
    "pi": math.pi,
    "e": math.e,
}


class SafeMathEvaluator:
    """Evaluates mathematical expressions safely using Abstract Syntax Trees without eval()."""

    def evaluate(self, node: ast.AST) -> float | int:
        if isinstance(node, ast.Expression):
            return self.evaluate(node.body)

        elif isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError(f"Unsupported constant type: {type(node.value)}")

        elif isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type not in SAFE_OPERATORS:
                raise ValueError(f"Unsupported binary operator: {op_type.__name__}")
            left = self.evaluate(node.left)
            right = self.evaluate(node.right)

            # Prevent excessive exponentiation denial of service
            if op_type == ast.Pow:
                if right > 1000 or left > 1000000:
                    raise ValueError("Exponentiation values too large.")

            # Zero division check
            if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
                raise ZeroDivisionError("Division by zero in mathematical expression.")

            return SAFE_OPERATORS[op_type](left, right)

        elif isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type not in SAFE_OPERATORS:
                raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
            operand = self.evaluate(node.operand)
            return SAFE_OPERATORS[op_type](operand)

        elif isinstance(node, ast.Name):
            if node.id in SAFE_FUNCTIONS and isinstance(SAFE_FUNCTIONS[node.id], (int, float)):
                return SAFE_FUNCTIONS[node.id]
            raise ValueError(f"Unknown variable or identifier: '{node.id}'")

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in SAFE_FUNCTIONS:
                func = SAFE_FUNCTIONS[node.func.id]
                args = [self.evaluate(arg) for arg in node.args]
                return func(*args)
            raise ValueError(f"Unsupported function call: '{ast.unparse(node.func) if hasattr(ast, 'unparse') else 'function'}'")

        else:
            raise ValueError(f"Unsupported syntax tree element: {type(node).__name__}")


class CalculatorTool(BaseTool):
    """Tool for safely evaluating mathematical expressions."""

    name = "calculator"
    description = "Perform mathematical calculations safely (e.g. arithmetic, powers, square roots, percentages)."
    permission_level = PermissionLevel.SAFE
    category = "computation"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="expression",
                    type="string",
                    description="Mathematical expression to calculate (e.g., '125 * 48', 'sqrt(144) + 25').",
                    required=True,
                )
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        expr = arguments.get("expression", "").strip()
        if not expr:
            return ToolResult.fail(
                tool_name=self.name,
                code="EMPTY_EXPRESSION",
                message="Calculation expression cannot be empty.",
            )

        try:
            # Parse into AST expression
            parsed = ast.parse(expr, mode="eval")
            evaluator = SafeMathEvaluator()
            computed_value = evaluator.evaluate(parsed)

            # Clean integer format if no decimal part
            if isinstance(computed_value, float) and computed_value.is_integer():
                computed_value = int(computed_value)

            return ToolResult.ok(
                tool_name=self.name,
                output=computed_value,
                metadata={"expression": expr},
            )
        except ZeroDivisionError as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="DIVISION_BY_ZERO",
                message=str(e),
            )
        except SyntaxError:
            return ToolResult.fail(
                tool_name=self.name,
                code="SYNTAX_ERROR",
                message=f"Invalid mathematical syntax in expression: '{expr}'",
            )
        except Exception as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="CALCULATION_ERROR",
                message=f"Could not compute '{expr}': {str(e)}",
            )
