
from langgraph.types import Command

from app.agent.graph import build_graph
from app.agent.state import create_initial_state
from app.schemas.request import HiringRequest


def test_clear_request_skips_interrupt():
    graph = build_graph()

    request = HiringRequest(
        role="Data Analyst",
        location="Bangalore",
    )

    state = create_initial_state(request)

    result = graph.invoke(
        state,
        config={"configurable": {"thread_id": "clear-test"}},
    )

    assert "__interrupt__" not in result
    assert result["search_plan"] is not None
    assert result["search_plan"].location == "Bangalore"


def test_ambiguous_request_pauses():
    graph = build_graph()

    request = HiringRequest(
        role="Engineer",
        location="Texas",
    )

    state = create_initial_state(request)

    config = {
        "configurable": {
            "thread_id": "ambiguous-test"
        }
    }

    result = graph.invoke(state, config=config)

    assert "__interrupt__" in result

    interruption = result["__interrupt__"][0]

    assert interruption.value["type"] == "clarification_required"
    assert len(interruption.value["questions"]) == 2


def test_ambiguous_request_resumes():
    graph = build_graph()

    request = HiringRequest(
        role="Engineer",
        location="Texas",
    )

    state = create_initial_state(request)

    config = {
        "configurable": {
            "thread_id": "resume-test"
        }
    }

    # First execution: graph pauses.
    paused_result = graph.invoke(state, config=config)

    assert "__interrupt__" in paused_result

    # Second execution: resume the same thread.
    result = graph.invoke(
        Command(
            resume={
                "role_specialization": "Software Engineer",
                "location_scope": "Austin, Texas",
            }
        ),
        config=config,
    )

    assert "__interrupt__" not in result

    assert result["request"].role == "Software Engineer"
    assert result["request"].location == "Austin, Texas"

    assert result["search_plan"] is not None
    assert result["search_plan"].location == "Austin, Texas"

    assert len(result["clarification_answers"]) == 2
