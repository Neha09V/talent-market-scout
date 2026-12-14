
from app.agent.state import create_initial_state
from app.schemas.request import HiringRequest


def test_initial_state():
    request = HiringRequest(
        role="Data Analyst",
        location="Bangalore"
    )

    state = create_initial_state(request)

    assert state["request"].role == "Data Analyst"
    assert state["search_attempts"] == 0
    assert state["max_search_retries"] == 2
    assert state["postings"] == []
    assert state["market_brief"] is None


def test_request_validation():
    request = HiringRequest(
        role="Software Engineer",
        location="India",
        work_mode="remote",
        currency="INR"
    )

    assert request.work_mode == "remote"
    assert request.currency == "INR"


def test_invalid_request():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        HiringRequest(
            role="",
            location="Bangalore"
        )
