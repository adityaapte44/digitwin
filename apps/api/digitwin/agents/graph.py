"""8-agent LangGraph graph (Planner -> Vision -> Sensor -> Maintenance ->
Prediction -> Explanation -> Report -> Coordinator).

This is the stub for the full multi-agent system described in the product
spec. Vision, Sensor, Maintenance, Prediction, and Coordinator query real
data (sensor_readings, MaintenanceEvent, TwinObject — via `state["_db"]`,
see below) and, where relevant, call through services/ai/adapter.py, so
they work in mock or OpenAI mode. Planner, Explanation, and Report are
still pass-through stubs — see each node's docstring in agents/nodes/ for
its intended real responsibility (conditional routing, RAG-grounded
synthesis, PDF-ready formatting). The graph is real and runnable
(`ainvoke`) end-to-end.

Real plan: Planner conditionally routes to a parallel fan-out of Vision/
Sensor/Maintenance (rather than the fixed linear sequence below), and
Explanation draws on RAG-retrieved document context (routers/rag.py).

Nodes that need DB access read it from `state["_db"]` rather than having a
session bound into the compiled graph at build time — the graph structure
is compiled once and cached (see get_compiled_graph), but each caller's
AsyncSession is only valid for that caller's request, so it's threaded
through per-invocation state instead.
"""
from typing import TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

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

# AsyncSession must be a real (not TYPE_CHECKING-only) import: LangGraph's
# StateGraph calls typing.get_type_hints() on TwinAgentState at graph-build
# time to resolve every field's annotation, including this one — a
# TYPE_CHECKING-guarded import leaves the name undefined at runtime and
# get_type_hints raises NameError when it tries to eval the forward ref.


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
    _db: AsyncSession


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
    db: AsyncSession,
    project_id: str,
    question: str,
    twin_object_id: str | None = None,
    context: str = "",
) -> TwinAgentState:
    graph = get_compiled_graph()
    initial_state: TwinAgentState = {
        "project_id": project_id,
        "twin_object_id": twin_object_id,
        "question": question,
        "context": context,
        "_db": db,
    }
    return await graph.ainvoke(initial_state)
