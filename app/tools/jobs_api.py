
from pydantic import BaseModel, Field
from langchain.tools import tool

from app.services.job_search import search_adzuna_jobs


class JobSearchInput(BaseModel):
    query: str = Field(
        description="Job title or keywords to search for."
    )

    location: str = Field(
        description="City, state, or region where jobs should be searched."
    )

    page: int = Field(
        default=1,
        ge=1,
        le=5,
        description="Search results page number."
    )

    results_per_page: int = Field(
        default=50,
        ge=1,
        le=50,
        description="Number of job postings to retrieve per page."
    )

    max_days_old: int = Field(
        default=30,
        ge=1,
        le=365,
        description="Only retrieve jobs posted within this many days."
    )


@tool(args_schema=JobSearchInput)
def search_jobs(
    query: str,
    location: str,
    page: int = 1,
    results_per_page: int = 50,
    max_days_old: int = 30,
) -> list[dict]:
    """
    Search real job postings using the Adzuna API.

    Returns normalized job posting records.
    """

    jobs = search_adzuna_jobs(
        query=query,
        location=location,
        page=page,
        results_per_page=results_per_page,
        max_days_old=max_days_old,
    )

    return [
        job.model_dump()
        for job in jobs
    ]


JOB_TOOLS = [search_jobs]
