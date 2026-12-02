
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

from app.graph.state import ProcurementState
from app.graph.nodes import (
    compliance_node,
    commercial_node,
    risk_node,
    combine_node,
    human_review_node,
    apply_evidence_node,
    route_after_combine,
)


# Shared checkpointer so separate graph instances can resume
# workflows using the same thread ID.
checkpointer = InMemorySaver()


def build_procurement_graph():
    """Build and compile the procurement analysis workflow."""

    workflow = StateGraph(ProcurementState)

    # Register nodes
    workflow.add_node("compliance", compliance_node)
    workflow.add_node("commercial", commercial_node)
    workflow.add_node("risk", risk_node)
    workflow.add_node("combine", combine_node)
    workflow.add_node("human_review", human_review_node)
    workflow.add_node("apply_evidence", apply_evidence_node)

    # Initial parallel analysis
    workflow.add_edge(START, "compliance")
    workflow.add_edge(START, "commercial")
    workflow.add_edge(START, "risk")

    # Wait for all three branches
    workflow.add_edge(
        ["compliance", "commercial", "risk"],
        "combine",
    )

    # Route after combining results
    workflow.add_conditional_edges(
        "combine",
        route_after_combine,
        {
            "human_review": "human_review",
            "end": END,
        },
    )

    # After receiving human evidence, reevaluate vendors.
    workflow.add_edge("human_review", "apply_evidence")

    # Run all three analysis branches again.
    workflow.add_edge("apply_evidence", "compliance")
    workflow.add_edge("apply_evidence", "commercial")
    workflow.add_edge("apply_evidence", "risk")

    return workflow.compile(checkpointer=checkpointer)
