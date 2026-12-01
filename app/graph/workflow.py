
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import InMemorySaver

from app.graph.state import ProcurementState
from app.graph.nodes import (
    compliance_node,
    commercial_node,
    risk_node,
    combine_node,
    human_review_node,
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

    # Run the three analysis branches in parallel
    workflow.add_edge(START, "compliance")
    workflow.add_edge(START, "commercial")
    workflow.add_edge(START, "risk")

    # Wait for all branches before combining
    workflow.add_edge(
        ["compliance", "commercial", "risk"],
        "combine",
    )

    # Decide whether human review is needed
    workflow.add_conditional_edges(
        "combine",
        route_after_combine,
        {
            "human_review": "human_review",
            "end": END,
        },
    )

    # Finish after human review
    workflow.add_edge("human_review", END)

    return workflow.compile(checkpointer=checkpointer)
