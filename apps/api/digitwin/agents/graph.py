"""8-agent LangGraph graph (Planner -> Vision -> Sensor -> Maintenance ->
Prediction -> Explanation -> Report -> Coordinator).

This is the stub for the full multi-agent system described in the product
spec. Only Coordinator and Prediction are wired to real logic today (both
call through services/ai/adapter.py, so they work in mock or OpenAI mode);
the other five nodes are pass-through stubs — see each node's docstring in
agents/nodes/ for its intended real responsibility. The graph is real and
runnable (`ainvoke`) end-to-end today; it just doesn't do more than
Prediction/Coordinator's work until the stub nodes are filled in.

Real plan: Planner conditionally routes to a parallel fan-out of Vision/
Sensor/Maintenance (rather than the fixed linear sequence below), and
Explanation draws on RAG-retrieved document context (routers/rag.py).
"""
from typing import TypedDict

from langgraph.graph import END, StateGraph

from digitwin.agents.nodes import (
    coordinator,
    explanation,
    maintenance,
    planner,
    prediction,
    report,
    sensor,
    vision,
)


class TwinAgentState(TypedDict, total=False):
    project_id: str
    twin_object_id: str | None
    question: str | None
    context: str
    plan: str
    vision_findings: str
    sensor_findings: str
    maintenance_findings: str
    prediction: str
    explanation: str
    report: str
    final_answer: str


def build_graph():
    graph = StateGraph(TwinAgentState)
    graph.add_node("planner", planner.run)
    graph.add_node("vision", vision.run)
    graph.add_node("sensor", sensor.run)
    graph.add_node("maintenance", maintenance.run)
    graph.add_node("prediction", prediction.run)
    graph.add_node("explanation", explanation.run)
    graph.add_node("report", report.run)
    graph.add_node("coordinator", coordinator.run)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "vision")
    graph.add_edge("vision", "sensor")
    graph.add_edge("sensor", "maintenance")
    graph.add_edge("maintenance", "prediction")
    graph.add_edge("prediction", "explanation")
    graph.add_edge("explanation", "report")
    graph.add_edge("report", "coordinator")
    graph.add_edge("coordinator", END)

    return graph.compile()


_compiled_graph = None


def get_compiled_graph():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


async def run_agent_graph(
    project_id: str, question: str, twin_object_id: str | None = None, context: str = ""
) -> TwinAgentState:
    graph = get_compiled_graph()
    initial_state: TwinAgentState = {
        "project_id": project_id,
        "twin_object_id": twin_object_id,
        "question": question,
        "context": context,
    }
    return await graph.ainvoke(initial_state)
