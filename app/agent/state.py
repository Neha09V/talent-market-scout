
from typing import Any, TypedDict

from app.schemas.request import HiringRequest
from app.schemas.search import SearchPlan
from app.schemas.market_brief import MarketBrief


class JobPosting(TypedDict, total=False):
    external_id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    posted_at: str | None
    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    salary_period: str
    source: str
    salary_is_predicted: bool


class TalentScoutState(TypedDict):
    # User request and clarification
    request: HiringRequest | None
    is_request_clear: bool
    clarification_questions: list[str]
    clarification_answers: dict[str, str]

    # Search planning and discovery
    search_plan: SearchPlan | None
    postings: list[dict[str, Any]]
    search_attempts: int
    max_search_retries: int
    has_enough_postings: bool

    # Search tracking
    search_queries: list[str]
    total_api_calls: int
    search_errors: list[str]

    # Market analysis and final output
    market_analysis: dict[str, Any] | None
    market_brief: MarketBrief | None

    # General execution notes
    errors: list[str]
    assumptions: list[str]


    # Final report outputs
    report_data: dict[str, Any] | None
    report_json: str | None
    report_markdown: str | None



def create_initial_state(request: HiringRequest) -> TalentScoutState:
    return {
        "request": request,
        "is_request_clear": False,
        "clarification_questions": [],
        "clarification_answers": {},

        "search_plan": None,
        "postings": [],
        "search_attempts": 0,
        "max_search_retries": 2,
        "has_enough_postings": False,

        "search_queries": [],
        "total_api_calls": 0,
        "search_errors": [],

        "market_analysis": None,
        "market_brief": None,

        "errors": [],
        "assumptions": [],


        "report_data": None,
        "report_json": None,
        "report_markdown": None,

    }
