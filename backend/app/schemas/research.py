"""AI research agent, session history, and saved research schemas."""

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, Field


class ResearchRunRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    session_id: Optional[str] = None


class ToolExecutionOut(BaseModel):
    id: str
    step_index: int
    tool_name: str
    input_json: dict[str, Any]
    output_json: dict[str, Any]
    sources_json: List[dict[str, Any]]
    status: str
    duration_ms: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ResearchMessageOut(BaseModel):
    id: str
    role: str
    content: str
    metadata_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class ResearchSessionOut(BaseModel):
    id: str
    title: str
    question: str
    task_type: str
    status: str
    ai_mode: str
    model_name: str
    plan_json: List[str]
    summary: str
    methodology: str
    findings_json: dict[str, Any]
    limitations: str
    sources_json: List[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    messages: List[ResearchMessageOut] = Field(default_factory=list)
    tool_executions: List[ToolExecutionOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class ResearchHistoryItem(BaseModel):
    id: str
    title: str
    question: str
    task_type: str
    status: str
    ai_mode: str
    tool_count: int
    created_at: datetime
    updated_at: datetime


class SaveResearchRequest(BaseModel):
    session_id: str
    title: Optional[str] = Field(default=None, max_length=255)
    notes: str = Field(default="", max_length=4000)
    tags: List[str] = Field(default_factory=list, max_length=10)


class SavedResearchOut(BaseModel):
    id: str
    session_id: str
    title: str
    notes: str
    tags_json: List[str]
    created_at: datetime

    model_config = {"from_attributes": True}
