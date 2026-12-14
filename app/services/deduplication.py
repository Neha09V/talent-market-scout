
import re
from app.schemas.job import JobPosting


def deduplicate_postings(
    postings: list[dict | JobPosting],
) -> list[dict]:
    """
    Remove duplicate jobs using provider ID.

    Falls back to normalized title, company and location
    when an external ID is unavailable.
    """

    unique_jobs = {}
    seen_fallback_keys = set()

    for posting in postings:

        if isinstance(posting, JobPosting):
            job = posting.model_dump()
        else:
            job = posting

        external_id = str(job.get("external_id") or "").strip()
        source = str(job.get("source") or "unknown").lower()

        if external_id:
            key = f"{source}:{external_id}"

            if key in unique_jobs:
                continue

            unique_jobs[key] = job
            continue

        fallback_key = (
            re.sub(r"\W+", "", job.get("title", "").lower()),
            re.sub(r"\W+", "", job.get("company", "").lower()),
            re.sub(r"\W+", "", job.get("location", "").lower()),
        )

        if fallback_key in seen_fallback_keys:
            continue

        seen_fallback_keys.add(fallback_key)
        unique_jobs[str(fallback_key)] = job

    return list(unique_jobs.values())
