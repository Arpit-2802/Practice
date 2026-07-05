from langgraph.graph import END, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from agent.nodes import (
    execute_trade,
    fetch_market_data,
    fetch_news_context,
    log_outcome,
    reason_and_decide,
)
from agent.state import AgentState

CONFIDENCE_THRESHOLD = 0.7


def should_execute_trade(state: AgentState) -> str:
    """Conditional edge: only trade if confident and not hold."""
    if state["confidence"] > CONFIDENCE_THRESHOLD and state["decision"] != "hold":
        return "execute_trade"
    return "log_outcome"


graph = StateGraph(AgentState)

graph.add_node("fetch_market_data", fetch_market_data)
graph.add_node("fetch_news_context", fetch_news_context)
graph.add_node("reason_and_decide", reason_and_decide)
graph.add_node("execute_trade", execute_trade)
graph.add_node("log_outcome", log_outcome)

graph.set_entry_point("fetch_market_data")
graph.add_edge("fetch_market_data", "fetch_news_context")
graph.add_edge("fetch_news_context", "reason_and_decide")
graph.add_conditional_edges(
    "reason_and_decide",
    should_execute_trade,
    {"execute_trade": "execute_trade", "log_outcome": "log_outcome"},
)
graph.add_edge("execute_trade", "log_outcome")
graph.add_edge("log_outcome", END)

memory = MemorySaver()
app = graph.compile(checkpointer=memory)
