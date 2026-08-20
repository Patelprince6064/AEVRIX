"""Tool Schema definitions and OpenAI function-calling serialization."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class ParameterType(str, Enum):
    """JSON Schema compatible parameter types for tool parameters."""
    STRING = "string"
    NUMBER = "number"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"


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
class ParameterSchema:
    """Phase 5 compatible parameter definition (alias for ParameterProperty)."""
    type: Union[ParameterType, str] = ParameterType.STRING
    description: str = ""
    required: bool = True
    enum: Optional[List[Any]] = None
    default: Optional[Any] = None

    def to_dict(self) -> Dict[str, Any]:
        type_str = self.type.value if isinstance(self.type, ParameterType) else self.type
        prop: Dict[str, Any] = {
            "type": type_str,
            "description": self.description,
        }
        if self.enum:
            prop["enum"] = self.enum
        if self.default is not None:
            prop["default"] = self.default
        return prop


@dataclass
class ToolSchema:
    """Standardized schema describing a tool's capabilities and arguments.

    ``parameters`` can be:
      - a ``List[ParameterProperty]``  (original Phase 1-4 style), or
      - a ``Dict[str, ParameterSchema]`` (Phase 5 style).
    Both forms serialize identically.
    """
    name: str
    description: str
    parameters: Union[List[ParameterProperty], Dict[str, ParameterSchema]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert schema to normalized JSON dictionary."""
        properties: Dict[str, Any] = {}
        required: List[str] = []

        if isinstance(self.parameters, dict):
            # Phase 5 dict-style parameters
            for param_name, param in self.parameters.items():
                properties[param_name] = param.to_dict()
                if param.required:
                    required.append(param_name)
        else:
            # Phase 1-4 list-style parameters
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

