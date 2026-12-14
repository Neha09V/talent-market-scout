
import logging
import re
from typing import Any

from app.agent.state import TalentScoutState
from app.agent.job_discovery import discover_jobs_with_llm
from app.services.deduplication import deduplicate_postings
from app.schemas.search import SearchPlan
logger = logging.getLogger(__name__)

MIN_POSTINGS_THRESHOLD = 20

ROLE_VARIANTS = {
    "software developer": [
        "Software Developer",
        "Software Engineer",
        "Application Developer",
        "Full Stack Developer",
    ],
    "software engineer": [
        "Software Engineer",
        "Software Developer",
        "Application Developer",
        "Full Stack Developer",
    ],
    "python developer": [
        "Python Developer",
        "Python Software Engineer",
        "Backend Developer Python",
    ],
    "java developer": [
        "Java Developer",
        "Java Software Engineer",
        "Backend Developer Java",
    ],
    "data analyst": [
        "Data Analyst",
        "Business Data Analyst",
        "Reporting Analyst",
    ],
    "data scientist": [
        "Data Scientist",
        "Machine Learning Engineer",
        "Applied Scientist",
    ],
    "frontend developer": [
        "Frontend Developer",
        "Front End Engineer",
        "React Developer",
    ],
    "backend developer": [
        "Backend Developer",
        "Back End Engineer",
        "API Developer",
    ],
    "full stack developer": [
        "Full Stack Developer",
        "Full Stack Engineer",
        "Software Developer",
    ],
    "devops engineer": [
        "DevOps Engineer",
        "Cloud Engineer",
        "Site Reliability Engineer",
    ],
}


def fetch_postings(state: TalentScoutState) -> dict:
    """
    Fetch job postings using the current search plan.
    Deduplicate results and update search execution details.
    """

    plan = state.get("search_plan")
    if isinstance(plan, dict):
                plan = SearchPlan.model_validate(plan)
    request = state.get("request")

    if not plan or not request:
        return {
            "search_errors": ["Search plan or hiring request is missing."]
        }

    attempt_number = state.get("search_attempts", 0) + 1

    try:
        result = discover_jobs_with_llm(
            search_titles=plan.search_titles,
            location=plan.location,
            date_range_days=plan.date_range_days,
            target_postings=request.target_postings,
            seniority=request.seniority,
            work_mode=request.work_mode,
        )

        new_postings = result.get("postings", [])

        combined = deduplicate_postings(
            state.get("postings", []) + new_postings
        )

        # Limit the analysis dataset to the requested target.
        combined = combined[:request.target_postings]

        logger.info(
            "Search attempt %s returned %s new postings. "
            "Total unique postings: %s.",
            attempt_number,
            len(new_postings),
            len(combined),
        )

        return {
            "postings": combined,
            "search_attempts": attempt_number,
            "search_queries": (
                state.get("search_queries", [])
                + result.get("queries", [])
            ),
            "total_api_calls": (
                state.get("total_api_calls", 0)
                + result.get("api_calls", 0)
            ),
            "search_errors": (
                state.get("search_errors", [])
                + result.get("errors", [])
            ),
        }

    except RuntimeError as exc:
        if "authentication failed" in str(exc).lower():
            raise

        logger.exception("Job discovery failed.")

        return {
            "search_attempts": attempt_number,
            "search_errors": (
                state.get("search_errors", []) + [str(exc)]
            ),
        }

    except Exception as exc:
        logger.exception("Unexpected error during job discovery.")

        return {
            "search_attempts": attempt_number,
            "search_errors": (
                state.get("search_errors", []) + [str(exc)]
            ),
        }


def check_sufficiency(state: TalentScoutState) -> dict:
    """
    Check whether enough unique postings have been collected.
    """

    request = state.get("request")
    postings = state.get("postings", [])

    if not request:
        return {"has_enough_postings": False}

    target = request.target_postings
    posting_count = len(postings)

    return {
        "has_enough_postings": posting_count >= target
    }


def broaden_search(state: TalentScoutState) -> dict:
    """
    Broaden the search using related job title variations.
    """

    plan = state.get("search_plan")
    request = state.get("request")

    if not plan or not request:
        return {
            "errors": ["Cannot broaden search without a search plan."]
        }

    original_role = request.role.strip()
    normalized_role = original_role.lower()

    variants = ROLE_VARIANTS.get(normalized_role, [])

    if not variants:
        # Remove common seniority terms to broaden the title.
        broadened_role = re.sub(
            r"\b(junior|senior|entry[- ]level|mid[- ]level|"
            r"associate|graduate|intern|lead)\b",
            "",
            original_role,
            flags=re.IGNORECASE,
        ).strip()

        variants = [broadened_role or original_role]

    existing_titles = set(
        title.lower() for title in plan.search_titles
    )

    new_titles = [
        title
        for title in variants
        if title.lower() not in existing_titles
    ]

    if not new_titles:
        new_titles = variants

    updated_titles = list(dict.fromkeys(
        plan.search_titles + new_titles
    ))

    updated_plan = plan.model_copy(
        update={
            "search_titles": updated_titles,
            "broadened": True,
            "broadening_reason": (
                "The initial search did not collect enough unique "
                "postings. Related job titles were added to broaden "
                "the search."
            ),
        }
    )

    logger.info(
        "Broadened search titles: %s",
        updated_titles,
    )

    return {
        "search_plan": updated_plan,
        "assumptions": (
            state.get("assumptions", [])
            + [
                "Related job title variations were used to broaden "
                "the search because the initial results were insufficient."
            ]
        ),
    }


def route_after_sufficiency(state: TalentScoutState) -> str:
    """
    Decide whether to continue searching or proceed to analysis.
    """

    if state.get("has_enough_postings", False):
        return "analyse"

    attempts = state.get("search_attempts", 0)
    max_attempts = 1 + state.get("max_search_retries", 2)

    if attempts >= max_attempts:
        logger.info(
            "Maximum search attempts reached. Proceeding with available postings."
        )
        return "analyse"

    return "broaden"
