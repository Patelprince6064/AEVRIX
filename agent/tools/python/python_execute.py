"""Python Code Execution Tool for Sandboxed Execution."""
import os
from typing import Any, Dict, List, Optional

from agent.tools.base import BaseTool, ToolCategory, ToolExecutionContext, ToolPermissionLevel, ToolResult
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema
from sandbox.manager import SandboxManager


class PythonExecuteTool(BaseTool):
    """Executes Python code in an isolated, sterile sandbox environment."""

    def __init__(
        self,
        upload_dir: str = "data/uploads",
        generated_dir: str = "data/generated",
        timeout_seconds: float = 30.0,
    ):
        super().__init__(
            name="python_execute",
            description="Execute Python code inside an isolated, safe sandbox environment. Supports pandas, numpy, and matplotlib (Agg) for data analysis and chart generation.",
            category=ToolCategory.CODE,
            permission_level=ToolPermissionLevel.RESTRICTED,
        )
        self.upload_dir = os.path.abspath(upload_dir)
        self.generated_dir = os.path.abspath(generated_dir)
        self.timeout_seconds = timeout_seconds
        self.sandbox = SandboxManager(generated_artifacts_dir=self.generated_dir)

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "code": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Python code to execute in the sandbox.",
                    required=True,
                ),
                "file_names": ParameterSchema(
                    type=ParameterType.ARRAY,
                    description="Optional list of input filenames/datasets in the upload storage to make available in the sandbox.",
                    required=False,
                ),
                "timeout_seconds": ParameterSchema(
                    type=ParameterType.NUMBER,
                    description="Execution timeout in seconds (default: 30s).",
                    required=False,
                ),
            },
        )

    def _resolve_input_files(self, file_names: List[str]) -> List[str]:
        resolved = []
        if not file_names or not os.path.exists(self.upload_dir):
            return resolved

        for name in file_names:
            clean_name = os.path.basename(name)
            p = os.path.join(self.upload_dir, clean_name)
            if os.path.exists(p):
                resolved.append(p)
            else:
                # search partial
                for fname in os.listdir(self.upload_dir):
                    if clean_name.lower() in fname.lower():
                        resolved.append(os.path.join(self.upload_dir, fname))
                        break
        return resolved

    async def execute(self, arguments: Dict[str, Any], context: Optional[ToolExecutionContext] = None) -> ToolResult:
        code = arguments.get("code", "").strip()
        if not code:
            return ToolResult.error_result(tool_name=self.name, error="Missing required parameter 'code'.")

        file_names = arguments.get("file_names") or []
        input_paths = self._resolve_input_files(file_names)
        timeout = float(arguments.get("timeout_seconds") or self.timeout_seconds)

        result, saved_artifacts = await self.sandbox.run_code(
            code=code,
            input_file_paths=input_paths,
            timeout_seconds=timeout,
        )

        output_data = result.to_dict()
        output_data["artifacts"] = saved_artifacts

        if not result.success:
            return ToolResult.error_result(
                tool_name=self.name,
                error=result.error_message or "Code execution failed.",
                output=output_data,
            )

        return ToolResult.success_result(tool_name=self.name, output=output_data)
