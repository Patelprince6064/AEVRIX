"""Python Data Analysis Tool for AEVRIX Agent."""
import os
from typing import Any, Dict, List, Optional

from agent.tools.base import BaseTool, ToolCategory, ToolExecutionContext, ToolPermissionLevel, ToolResult
from agent.tools.python.python_execute import PythonExecuteTool
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema


class PythonAnalyzeTool(BaseTool):
    """High-level tool for performing data analysis, aggregations, and chart plotting on datasets."""

    def __init__(
        self,
        upload_dir: str = "data/uploads",
        generated_dir: str = "data/generated",
    ):
        super().__init__(
            name="python_analyze",
            description="Analyze a tabular dataset (CSV or XLSX) using Python/Pandas in a sandbox to compute statistics, correlations, aggregations, and generate charts.",
            category=ToolCategory.CODE,
            permission_level=ToolPermissionLevel.RESTRICTED,
        )
        self.executor = PythonExecuteTool(upload_dir=upload_dir, generated_dir=generated_dir)

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "file_name": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Name or ID of the dataset file to analyze (e.g. 'sales.csv').",
                    required=True,
                ),
                "task_description": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Description of what to calculate or plot (e.g. 'Calculate monthly revenue and generate a bar chart').",
                    required=True,
                ),
                "generate_chart": ParameterSchema(
                    type=ParameterType.BOOLEAN,
                    description="Whether to generate a Matplotlib plot artifact (.png).",
                    required=False,
                ),
            },
        )

    def _generate_default_analysis_script(self, filename: str, generate_chart: bool = False) -> str:
        chart_code = ""
        if generate_chart:
            chart_code = """
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

num_cols = df.select_dtypes(include=['number']).columns
if len(num_cols) > 0:
    plt.figure(figsize=(10, 5))
    df[num_cols[0]].plot(kind='line' if len(df) > 10 else 'bar', title=f"Distribution of {num_cols[0]}")
    plt.tight_layout()
    plt.savefig("analysis_chart.png")
    print("Generated chart: analysis_chart.png")
"""

        return f"""import pandas as pd
import json

filename = "{filename}"
if filename.endswith(".csv"):
    df = pd.read_csv(filename)
elif filename.endswith(".xlsx"):
    df = pd.read_excel(filename)
else:
    df = pd.read_csv(filename)

print("=== DATASET OVERVIEW ===")
print(f"Shape: {{df.shape[0]}} rows, {{df.shape[1]}} columns")
print("\\n=== COLUMNS & TYPES ===")
print(df.dtypes.to_string())

print("\\n=== NUMERICAL SUMMARY ===")
print(df.describe().to_string())

print("\\n=== MISSING VALUES ===")
print(df.isnull().sum().to_string())

{chart_code}
"""

    async def execute(self, arguments: Dict[str, Any], context: Optional[ToolExecutionContext] = None) -> ToolResult:
        file_name = arguments.get("file_name", "").strip()
        task = arguments.get("task_description", "").strip()
        generate_chart = bool(arguments.get("generate_chart", False))

        if not file_name:
            return ToolResult.error_result(tool_name=self.name, error="Missing required parameter 'file_name'.")

        # Construct Python analysis script
        code = self._generate_default_analysis_script(file_name, generate_chart=generate_chart)

        # Delegate execution to sandboxed PythonExecuteTool
        exec_args = {
            "code": code,
            "file_names": [file_name],
            "timeout_seconds": 30.0,
        }
        return await self.executor.execute(exec_args, context=context)
