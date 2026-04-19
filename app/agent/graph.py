import structlog
from typing import Literal
from langgraph.graph import StateGraph, START, END

from app.agent.state import AgentState
from app.agent.nodes.signal_node import signal_agent_node
from app.agent.nodes.reasoning_node import reasoning_agent_node
from app.agent.nodes.action_node import action_agent_node

log = structlog.get_logger(__name__)

def route_after_reasoning(state: AgentState) -> Literal["action_node"]:
    """
    Conditional routing conceptually after reasoning node.
    Currently always routes to action_node.
    """
    return "action_node"


def build_guardiq_graph():
    """
    Builds and compiles the GuardIQ evaluation StateGraph.
    Pipeline:
      START -> signal_node -> reasoning_node -> action_node -> END
    """
    log.info("graph.build_guardiq_graph.start")
    
    workflow = StateGraph(AgentState)
    
    # 1. Add nodes
    workflow.add_node("signal_node", signal_agent_node)
    workflow.add_node("reasoning_node", reasoning_agent_node)
    workflow.add_node("action_node", action_agent_node)
    
    # 2. Set Entry Point
    workflow.add_edge(START, "signal_node")
    
    # 3. Connect nodes
    workflow.add_edge("signal_node", "reasoning_node")
    
    # 4. Conditional routing
    workflow.add_conditional_edges(
        "reasoning_node",
        route_after_reasoning,
        {"action_node": "action_node"}
    )
    
    # 5. Connect to END
    workflow.add_edge("action_node", END)
    
    # 6. Compile graph
    guardiq_graph = workflow.compile()
    
    log.info("graph.build_guardiq_graph.complete")
    return guardiq_graph

# Export compiled graph as requested
guardiq_graph = build_guardiq_graph()
