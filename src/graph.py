from langgraph.graph import END, START, StateGraph

from src.analysis_nodes import compute_stats_node, make_extract_skills_node, make_write_brief_node
from src.fetch_nodes import broaden, clean, finish_fetch, make_fetch_node, route_after_clean
from src.nodes import MAX_ASK_ROUNDS, ask_user, intake, make_parse_node, plan_search
from src.state import ScoutState
from src.tools import search_jobs

try:
    from langgraph.checkpoint.memory import InMemorySaver as MemorySaver
except ImportError:  # older LangGraph versions call it MemorySaver
    from langgraph.checkpoint.memory import MemorySaver


def route_after_parse(state):
    if state["clear"]:
        return "plan"
    if state["ask_rounds"] >= MAX_ASK_ROUNDS:
        return "plan"
    return "ask_user"


def route_after_plan(state):
    if state.get("error"):
        return "stop"
    return "fetch"


def route_after_fetch(state):
    if state.get("error"):
        return "stop"
    return "analyse"


def build_graph(parse_request, chat_model, tool=search_jobs):
    builder = StateGraph(ScoutState)
    builder.add_node("intake", intake)
    builder.add_node("parse", make_parse_node(parse_request))
    builder.add_node("ask_user", ask_user)
    builder.add_node("plan", plan_search)
    builder.add_node("fetch", make_fetch_node(chat_model, tool))
    builder.add_node("clean", clean)
    builder.add_node("broaden", broaden)
    builder.add_node("finish_fetch", finish_fetch)
    builder.add_node("extract_skills", make_extract_skills_node(chat_model))
    builder.add_node("compute_stats", compute_stats_node)
    builder.add_node("write_brief", make_write_brief_node(chat_model))

    builder.add_edge(START, "intake")
    builder.add_edge("intake", "parse")
    builder.add_conditional_edges("parse", route_after_parse, {"ask_user": "ask_user", "plan": "plan"})
    builder.add_edge("ask_user", "parse")
    builder.add_conditional_edges("plan", route_after_plan, {"fetch": "fetch", "stop": END})
    builder.add_edge("fetch", "clean")
    builder.add_conditional_edges("clean", route_after_clean, {"broaden": "broaden", "done": "finish_fetch"})
    builder.add_edge("broaden", "fetch")
    builder.add_conditional_edges("finish_fetch", route_after_fetch, {"analyse": "extract_skills", "stop": END})
    builder.add_edge("extract_skills", "compute_stats")
    builder.add_edge("compute_stats", "write_brief")
    builder.add_edge("write_brief", END)
    return builder.compile(checkpointer=MemorySaver())