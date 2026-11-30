"""LangGraph state definition for COSMOSCOPE AI research workflow."""

from typing import Any, Dict, List, TypedDict


class PlannedToolCall(TypedDict):
    tool_name: str
    arguments: Dict[str, Any]


class ExecutedToolRecord(TypedDict):
    step_index: int
    tool_name: str
    input_json: Dict[str, Any]
    output_json: Dict[str, Any]
    sources_json: List[Dict[str, Any]]
    status: str
    duration_ms: int


class ResearchAgentState(TypedDict):
    question: str
    ai_mode: str
    model_name: str
    subject: str
    task_type: str
    plan: List[str]
    pending_calls: List[PlannedToolCall]
    tool_results: List[ExecutedToolRecord]
    sources: List[Dict[str, Any]]
    missing_info: List[str]
    iteration: int
    max_iterations: int
    needs_more_research: bool
    title: str
    summary: str
    methodology: str
    key_points: List[str]
    limitations: str
    answer_markdown: str
