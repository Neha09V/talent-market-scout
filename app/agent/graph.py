
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from app.agent.state import TalentScoutState
from app.agent.nodes import (
    validate_request,
    clarify_request,
    plan_search,
)
from app.agent.routing import route_after_validation
from app.agent.discovery_nodes import (
    fetch_postings,
    check_sufficiency,
    broaden_search,
    route_after_sufficiency,
)
from app.agent.analysis_nodes import (
    analyse_market_node,
    generate_market_brief,
)
from app.agent.report_nodes import generate_reports


def build_graph():
    builder = StateGraph(TalentScoutState)

    # Request understanding
    builder.add_node("validate_request", validate_request)
    builder.add_node("clarify_request", clarify_request)
    builder.add_node("plan_search", plan_search)

    # Job discovery
    builder.add_node("fetch_postings", fetch_postings)
    builder.add_node("check_sufficiency", check_sufficiency)
    builder.add_node("broaden_search", broaden_search)

    # Market analysis
    builder.add_node("analyse_market", analyse_market_node)
    builder.add_node("generate_market_brief", generate_market_brief)

    # Final reports
    builder.add_node("generate_reports", generate_reports)

    builder.add_edge(START, "validate_request")

    builder.add_conditional_edges(
        "validate_request",
        route_after_validation,
        {
            "clarify": "clarify_request",
            "plan": "plan_search",
        },
    )

    builder.add_edge("clarify_request", "plan_search")

    # Discovery loop
    builder.add_edge("plan_search", "fetch_postings")
    builder.add_edge("fetch_postings", "check_sufficiency")

    builder.add_conditional_edges(
        "check_sufficiency",
        route_after_sufficiency,
        {
            "broaden": "broaden_search",
            "analyse": "analyse_market",
        },
    )

    builder.add_edge("broaden_search", "fetch_postings")

    # Analysis and brief
    builder.add_edge("analyse_market", "generate_market_brief")

    # JSON and Markdown report generation
    builder.add_edge("generate_market_brief", "generate_reports")
    builder.add_edge("generate_reports", END)

    serde = JsonPlusSerializer(
    allowed_msgpack_modules=[
        ("app.schemas.request", "HiringRequest"),
        ("app.schemas.search", "SearchPlan"),
    ]
)
    checkpointer = MemorySaver(serde=serde)

    return builder.compile(checkpointer=checkpointer)


graph = build_graph()
