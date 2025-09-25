"""
Data models for the AI Agent Task Delegation System.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    CLAIMED = "claimed"
    COMPLETED = "completed"
    FAILED = "failed"
    WAITING = "waiting"
    PENDING_CLARIFICATION = "pending_clarification"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class AgentStatus(str, Enum):
    ACTIVE = "active"
    BUSY = "busy"
    OFFLINE = "offline"
    INACTIVE = "inactive"


class ComplexityScores(BaseModel):
    cognitive: float = Field(ge=0.0, le=10.0)
    technical: float = Field(ge=0.0, le=10.0)
    context: float = Field(ge=0.0, le=10.0)
    time: float = Field(ge=0.0, le=10.0)
    overall: float = Field(ge=0.0, le=10.0)


class Task(BaseModel):
    id: str
    title: str
    description: str
    context: str
    priority: TaskPriority
    status: TaskStatus = TaskStatus.PENDING
    created_by: str
    created_at: datetime = Field(default_factory=datetime.now)
    claimed_by: Optional[str] = None
    claimed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    lock_expiry: Optional[datetime] = None
    dependencies: List[str] = Field(default_factory=list)
    complexity: Optional[ComplexityScores] = None
    token_count: Optional[int] = None


class Agent(BaseModel):
    id: str
    name: str
    capabilities: List[str]
    status: AgentStatus = AgentStatus.ACTIVE
    last_seen: datetime = Field(default_factory=datetime.now)
    current_tasks: List[str] = Field(default_factory=list)
    max_concurrent_tasks: int = 3
    complexity_range: Optional[Dict[str, float]] = None
    context_limits: Optional[Dict[str, int]] = None
    auth_token: str


class ClarificationThread(BaseModel):
    thread_id: str
    task_id: str
    requesting_agent: str
    questions: List[str]
    responses: List[str] = Field(default_factory=list)
    status: str = "active"
    created_at: datetime = Field(default_factory=datetime.now)


class OllamaModel(BaseModel):
    name: str
    size: str
    context_window: int
    actual_context: Optional[int] = None
    capabilities: List[str]
    performance_metrics: Optional[Dict[str, float]] = None
    status: str = "available"