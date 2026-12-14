
from langgraph.types import interrupt

from app.agent.state import TalentScoutState
from app.schemas.search import SearchPlan


# Generic role names that need further specification.
AMBIGUOUS_ROLES = {
    "engineer",
    "developer",
    "analyst",
    "designer",
    "consultant",
    "manager",
}

# Broad geographic regions that may need clarification.
BROAD_LOCATIONS = {
    "texas",
    "california",
    "florida",
    "new york",
    "united states",
    "usa",
}


def validate_request(state: TalentScoutState) -> dict:
    """
    Determine whether the hiring request has enough
    information to begin market research.
    """

    request = state["request"]

    if request is None:
        return {
            "is_request_clear": False,
            "clarification_questions": [
                "Please provide the job role and hiring location."
            ],
        }

    questions = []

    if request.role.lower().strip() in AMBIGUOUS_ROLES:
        questions.append(
            "Which engineering or professional specialization "
            "are you hiring for?"
        )

    if request.location.lower().strip() in BROAD_LOCATIONS:
        questions.append(
            "Do you mean a specific city or the entire region?"
        )

    return {
        "is_request_clear": len(questions) == 0,
        "clarification_questions": questions[:3],
    }


def clarify_request(state: TalentScoutState) -> dict:
    """
    Pause graph execution and wait for human clarification.

    Execution resumes at this interrupt when the user
    provides Command(resume=...).
    """

    questions = state["clarification_questions"]
    request = state["request"]

    user_response = interrupt({
        "type": "clarification_required",
        "message": "Your hiring request needs clarification.",
        "original_request": {
            "role": request.role if request else None,
            "location": request.location if request else None,
        },
        "questions": questions,
        "expected_answers": {
            "role_specialization": "Example: Software Engineering",
            "location_scope": "Example: Austin or Entire Texas",
        },
    })

    if not isinstance(user_response, dict):
        user_response = {}

    answers = {
        str(key): str(value).strip()
        for key, value in user_response.items()
        if value is not None and str(value).strip()
    }

    if request is None:
        return {
            "clarification_answers": answers,
            "errors": ["Original hiring request was missing."],
        }

    updated_role = (
        answers.get("role_specialization")
        or answers.get("role")
        or request.role
    )

    updated_location = (
        answers.get("location_scope")
        or answers.get("location")
        or request.location
    )

    updated_request = request.model_copy(
        update={
            "role": updated_role,
            "location": updated_location,
        }
    )

    assumptions = []

    if updated_role == request.role and "Which engineering" in " ".join(questions):
        assumptions.append(
            "Role specialization was not clarified; original role retained."
        )

    if updated_location == request.location and "specific city" in " ".join(questions):
        assumptions.append(
            "Location scope was not clarified; original location retained."
        )

    return {
        "request": updated_request,
        "clarification_answers": answers,
        "assumptions": assumptions,
        "is_request_clear": True,
    }


def plan_search(state: TalentScoutState) -> dict:
    """
    Create an initial deterministic search plan.

    We'll replace/extend this with LLM-generated
    title variants in the next milestone.
    """

    request = state["request"]

    if request is None:
        return {
            "errors": ["Cannot create search plan without a request."]
        }

    plan = SearchPlan(
        search_titles=[request.role],
        location=request.location,
        date_range_days=request.date_range_days,
        target_postings=request.target_postings,
    )

    return {"search_plan": plan}
