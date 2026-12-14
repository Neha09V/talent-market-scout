
import os
import logging

import httpx
from dotenv import load_dotenv

from app.schemas.job import JobPosting

load_dotenv()

logger = logging.getLogger(__name__)

BASE_URL = "https://api.adzuna.com/v1/api/jobs"


class AdzunaAPIError(Exception):
    """Raised when the Adzuna API request fails."""


def search_adzuna_jobs(
    query: str,
    location: str,
    page: int = 1,
    results_per_page: int = 50,
    max_days_old: int = 30,
) -> list[JobPosting]:

    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")
    country = os.getenv("ADZUNA_COUNTRY", "in").lower().strip()

    if not app_id or not app_key:
        raise AdzunaAPIError(
            "Adzuna API credentials are missing. "
            "Please configure ADZUNA_APP_ID and ADZUNA_APP_KEY."
        )

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not location or not location.strip():
        raise ValueError("Location cannot be empty.")

    if not country.isalpha() or len(country) != 2:
        raise AdzunaAPIError(
            "Invalid ADZUNA_COUNTRY. Use a two-letter country code."
        )

    if not 1 <= page <= 5:
        raise ValueError("Page must be between 1 and 5.")

    if not 1 <= results_per_page <= 50:
        raise ValueError("Results per page must be between 1 and 50.")

    if not 1 <= max_days_old <= 365:
        raise ValueError("Maximum days old must be between 1 and 365.")

    url = f"{BASE_URL}/{country}/search/{page}"

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "what": query.strip(),
        "where": location.strip(),
        "results_per_page": results_per_page,
        "max_days_old": max_days_old,
        "content-type": "application/json",
        "sort_by": "date",
    }

    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.get(url, params=params)
            response.raise_for_status()

            data = response.json()

        if not isinstance(data, dict):
            raise AdzunaAPIError(
                "Adzuna returned an unexpected response format."
            )

        raw_jobs = data.get("results", [])

        if not isinstance(raw_jobs, list):
            raise AdzunaAPIError(
                "Adzuna returned an invalid jobs list."
            )

        normalized_jobs = []

        for raw in raw_jobs:
            if not isinstance(raw, dict):
                continue

            try:
                job = JobPosting(
                    external_id=str(raw.get("id", "")),
                    title=raw.get("title") or "Unknown title",
                    company=(
                        raw.get("company", {}).get("display_name")
                        if isinstance(raw.get("company"), dict)
                        else "Unknown company"
                    ),
                    location=(
                        raw.get("location", {}).get("display_name")
                        if isinstance(raw.get("location"), dict)
                        else location
                    ),
                    description=raw.get("description") or "",
                    url=raw.get("redirect_url") or "",
                    posted_at=raw.get("created"),
                    salary_min=raw.get("salary_min"),
                    salary_max=raw.get("salary_max"),
                    salary_currency=raw.get("salary_currency"),
                    salary_period="unknown",
                    source="Adzuna",
                    salary_is_predicted=bool(
                        raw.get("salary_is_predicted", False)
                    ),
                )

                if job.external_id and job.title:
                    normalized_jobs.append(job)

            except Exception as exc:
                logger.warning(
                    "Skipping malformed Adzuna job: %s",
                    exc,
                )
                continue

        logger.info(
            "Adzuna returned %s valid jobs for query '%s' in '%s'.",
            len(normalized_jobs),
            query,
            location,
        )

        return normalized_jobs

    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code

        if status_code == 429:
            message = "Adzuna rate limit exceeded. Please try again later."
        elif status_code in (401, 403):
            message = "Adzuna authentication failed. Check your API credentials."
        else:
            message = f"Adzuna API returned HTTP {status_code}."

        logger.error(message)
        raise AdzunaAPIError(message) from exc

    except httpx.TimeoutException as exc:
        logger.error("Adzuna API request timed out.")
        raise AdzunaAPIError(
            "Adzuna API request timed out."
        ) from exc

    except httpx.RequestError as exc:
        logger.error("Adzuna connection error: %s", exc)
        raise AdzunaAPIError(
            "Could not connect to the Adzuna API."
        ) from exc

    except ValueError as exc:
        logger.error("Invalid Adzuna response: %s", exc)
        raise AdzunaAPIError(
            "Adzuna returned invalid JSON."
        ) from exc
