from pydantic import BaseModel, Field
from typing import Any
from enum import Enum
from datetime import datetime ,timezone

class TaskStatus(str,Enum):
    PENDING ="pending"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"

class PlanStatus(str, Enum):
    DRAFT = "draft"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ExecutionTask(BaseModel):
    task_id: str
    agent_type: str
    description: str
    dependencies: list[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    input_context: dict[str,Any]

class ExecutionPlan(BaseModel):
    plan_id: str
    event_id:str
    tasks: list[ExecutionTask]
    status: PlanStatus = PlanStatus.DRAFT
    created_at: datetime = Field(default_factory= lambda: datetime.now(timezone.utc))

