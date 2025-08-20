# agents/tools.py
from __future__ import annotations
from typing import Callable, Dict, Any
from pydantic import BaseModel
from jsonschema import validate, ValidationError

class Tool(BaseModel):
    name: str
    schema: Dict[str, Any]
    call: Callable[..., Any]
    est_cost: float = 0.0
    timeout_s: int = 60

REGISTRY: Dict[str, Tool] = {}

def register(tool: Tool):
    REGISTRY[tool.name] = tool

def run_tool(name: str, **kwargs):
    t = REGISTRY[name]
    try:
        validate(kwargs, {"type":"object","properties": t.schema, "additionalProperties": True})
    except ValidationError:
        # Soft-fail: log and continue anyway
        pass
    return t.call(**kwargs)
