"""Compiled LangGraph StateGraph with conditional routing for BriefReady."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.workflow.nodes import (
    analyze_requirements_node,
    explain_options_node,
    generate_next_question_node,
    generate_project_brief_node,
    identify_requirement_areas_node,
    interpret_user_response_node,
    understand_project_node,
    update_conversation_state_node,
)
from app.workflow.state import DiscoveryState


def _route_entry(state: DiscoveryState) -> str:
    action = state.get("action", "start")
    if action == "start":
        return "understand_project"
    if action == "explain":
        return "explain_options"
    if action == "answer":
        return "interpret_user_response"
    if action == "next_question":
        return "update_conversation_state"
    if action == "generate_brief":
        return "generate_project_brief"
    return "generate_next_question"


def _route_after_interpret(state: DiscoveryState) -> str:
    interp = state.get("interpretation") or {}
    if interp.get("needs_explanation"):
        return "explain_options"
    return "analyze_requirements"


def _route_after_update(state: DiscoveryState) -> str:
    if state.get("action") == "explain":
        return END
    interp = state.get("interpretation") or {}
    if interp.get("needs_explanation"):
        return END
    return "generate_next_question"


def build_discovery_graph():
    """Compile the stateful adaptive discovery workflow."""
    graph = StateGraph(DiscoveryState)

    graph.add_node("understand_project", understand_project_node)
    graph.add_node("identify_requirement_areas", identify_requirement_areas_node)
    graph.add_node("interpret_user_response", interpret_user_response_node)
    graph.add_node("explain_options", explain_options_node)
    graph.add_node("analyze_requirements", analyze_requirements_node)
    graph.add_node("update_conversation_state", update_conversation_state_node)
    graph.add_node("generate_next_question", generate_next_question_node)
    graph.add_node("generate_project_brief", generate_project_brief_node)

    graph.add_conditional_edges(
        START,
        _route_entry,
        {
            "understand_project": "understand_project",
            "explain_options": "explain_options",
            "interpret_user_response": "interpret_user_response",
            "update_conversation_state": "update_conversation_state",
            "generate_project_brief": "generate_project_brief",
            "generate_next_question": "generate_next_question",
        },
    )

    # Start flow: understand -> identify areas -> analyze initial -> update -> next question -> brief
    graph.add_edge("understand_project", "identify_requirement_areas")
    graph.add_edge("identify_requirement_areas", "analyze_requirements")

    # Answer flow: interpret -> (explain OR analyze)
    graph.add_conditional_edges(
        "interpret_user_response",
        _route_after_interpret,
        {
            "explain_options": "explain_options",
            "analyze_requirements": "analyze_requirements",
        },
    )

    # Explanation returns to unanswered question without overwriting it
    graph.add_edge("explain_options", "update_conversation_state")

    # Analysis updates state then moves to question generation
    graph.add_edge("analyze_requirements", "update_conversation_state")

    graph.add_conditional_edges(
        "update_conversation_state",
        _route_after_update,
        {
            "generate_next_question": "generate_next_question",
            END: END,
        },
    )

    graph.add_edge("generate_next_question", "generate_project_brief")
    graph.add_edge("generate_project_brief", END)

    return graph.compile()


discovery_workflow = build_discovery_graph()
