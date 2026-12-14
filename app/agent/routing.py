
from app.agent.state import TalentScoutState


def route_after_validation(
    state: TalentScoutState
) -> str:
    """
    Route to clarification when the request is ambiguous.
    Otherwise continue directly to search planning.
    """

    if not state["is_request_clear"]:
        return "clarify"

    return "plan"
