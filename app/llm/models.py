
from enum import Enum
from pydantic import BaseModel, Field
from typing import Any


class LLMTask(str, Enum):
    DOCUMENTATION = "documentation"
    CLASSIFICATION = "classification"
    AGENT_DECISION = "agent_decision"
    KNOWLEDGE_SYNTHESIS = "knowledge_synthesis"


class LLMRequest(BaseModel):
    system_prompt: str
    prompt: str
    task: LLMTask
    response_schema: type[BaseModel] | None = None


class LLMResult(BaseModel):
    content: str
    task: LLMTask
    model: str | None = None
    usage: dict[str, Any] = Field(default_factory=dict)

class LLMConfig(BaseModel):
    provider:str
    model: str
    api_key: str 
    timeout: int = Field(default = 60)
    temperature: float = Field(default=0.2,le=1.0,ge=0.0)

