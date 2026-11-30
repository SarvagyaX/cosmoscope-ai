"""Compiled LangGraph StateGraph for bounded scientific research workflows."""

from langgraph.graph import END, START, StateGraph

from app.agents.nodes import (
    classify_and_plan_node,
    execute_tools_node,
    synthesize_answer_node,
    validate_and_decide_node,
)
from app.agents.state import ResearchAgentState


def _route_after_validation(state: ResearchAgentState) -> str:
    if state.get("needs_more_research") and state.get("iteration", 0) < state.get("max_iterations", 2):
        return "execute_tools"
    return "synthesize_answer"


def build_research_graph():
    """Construct and compile the bounded COSMOSCOPE AI research workflow."""
    graph = StateGraph(ResearchAgentState)
    graph.add_node("classify_and_plan", classify_and_plan_node)
    graph.add_node("execute_tools", execute_tools_node)
    graph.add_node("validate_and_decide", validate_and_decide_node)
    graph.add_node("synthesize_answer", synthesize_answer_node)

    graph.add_edge(START, "classify_and_plan")
    graph.add_edge("classify_and_plan", "execute_tools")
    graph.add_edge("execute_tools", "validate_and_decide")
    graph.add_conditional_edges(
        "validate_and_decide",
        _route_after_validation,
        {
            "execute_tools": "execute_tools",
            "synthesize_answer": "synthesize_answer",
        },
    )
    graph.add_edge("synthesize_answer", END)
    return graph.compile()


research_graph = build_research_graph()


async def run_research_agent(question: str, max_iterations: int = 2) -> ResearchAgentState:
    """Execute the compiled LangGraph agent for a scientific question."""
    initial_state: ResearchAgentState = {
        "question": question,
        "ai_mode": "deterministic_fallback",
        "model_name": "cosmoscope-deterministic-v1",
        "subject": "",
        "task_type": "general_astro",
        "plan": [],
        "pending_calls": [],
        "tool_results": [],
        "sources": [],
        "missing_info": [],
        "iteration": 0,
        "max_iterations": max_iterations,
        "needs_more_research": False,
        "title": "",
        "summary": "",
        "methodology": "",
        "key_points": [],
        "limitations": "",
        "answer_markdown": "",
    }
    final_state = await research_graph.ainvoke(initial_state)
    return final_state
