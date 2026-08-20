"""Tool Schema definitions and OpenAI function-calling serialization."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ParameterProperty:
    """Definition for a single parameter in a tool schema."""
    name: str
    type: str  # "string", "number", "integer", "boolean", "array", "object"
    description: str
    required: bool = True
    enum: Optional[List[Any]] = None
    default: Optional[Any] = None

    def to_dict(self) -> Dict[str, Any]:
        prop: Dict[str, Any] = {
            "type": self.type,
            "description": self.description,
        }
        if self.enum:
            prop["enum"] = self.enum
        if self.default is not None:
            prop["default"] = self.default
        return prop


@dataclass
class ToolSchema:
    """Standardized schema describing a tool's capabilities and arguments."""
    name: str
    description: str
    parameters: List[ParameterProperty] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert schema to normalized JSON dictionary."""
        properties: Dict[str, Any] = {}
        required: List[str] = []

        for param in self.parameters:
            properties[param.name] = param.to_dict()
            if param.required:
                required.append(param.name)

        return {
            "name": self.name,
            "description": self.description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        }

    def to_openai_tool(self) -> Dict[str, Any]:
        """Convert schema to OpenAI tool call format."""
        return {
            "type": "function",
            "function": self.to_dict(),
        }
