"""The LangGraph StateGraph.

    START -> intake -> interpret_request --(clear?)--> plan_search --(approval on?)--> review_plan
                          ^        |no                     |off                          |
                          |        v                       v                             v
                          +---- ask_user [PAUSE]       fetch_postings <------------------+
                                                         |    ^
                                         (enough?) no ---+    | broaden_search (max 2)
                                                         |----+
                                                    yes / retries used up
                                                         v
                                     Send x N -> analyse_batch (parallel) -> merge_analysis -> write_brief -> END
"""

from __future__ import annotations

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore

from . import nodes
from .nodes import ScoutContext
from .state import ScoutState


def build_graph(checkpointer: BaseCheckpointSaver | None = None, store: BaseStore | None = None):
    g = StateGraph(ScoutState, context_schema=ScoutContext)

    g.add_node("intake", nodes.intake)
    g.add_node("interpret_request", nodes.interpret_request)
    g.add_node("ask_user", nodes.ask_user)
    g.add_node("plan_search", nodes.plan_search)
    g.add_node("review_plan", nodes.review_plan)
    g.add_node("fetch_postings", nodes.fetch_postings)
    g.add_node("broaden_search", nodes.broaden_search)
    g.add_node("analyse_batch", nodes.analyse_batch)
    g.add_node("merge_analysis", nodes.merge_analysis)
    g.add_node("write_brief", nodes.write_brief)

    g.add_edge(START, "intake")
    g.add_edge("intake", "interpret_request")
    # Decision 1: clarify or skip.
    g.add_conditional_edges("interpret_request", nodes.route_after_interpret, ["ask_user", "plan_search"])
    g.add_edge("ask_user", "interpret_request")  # resume -> re-interpret with the answers
    g.add_conditional_edges("plan_search", nodes.route_after_plan, ["review_plan", "fetch_postings"])
    g.add_edge("review_plan", "fetch_postings")
    # Decision 2: enough postings, or broaden and fetch again (then fan out analysis).
    g.add_conditional_edges(
        "fetch_postings", nodes.route_after_fetch, ["broaden_search", "analyse_batch", "merge_analysis"]
    )
    g.add_edge("broaden_search", "fetch_postings")
    g.add_edge("analyse_batch", "merge_analysis")  # fan-in: waits for every Send task
    g.add_edge("merge_analysis", "write_brief")
    g.add_edge("write_brief", END)

    return g.compile(checkpointer=checkpointer or InMemorySaver(), store=store)
