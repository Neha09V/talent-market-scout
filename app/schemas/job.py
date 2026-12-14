
from typing import Literal

from pydantic import BaseModel, Field


class JobPosting(BaseModel):
    """Common representation of a job from any supported API."""

    external_id: str
    title: str
    company: str
    location: str

    description: str = ""
    url: str
    posted_at: str | None = None

    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None

    # Annual, monthly, hourly, or unknown.
    salary_period: Literal[
        "annual", "monthly", "hourly", "unknown"
    ] = "unknown"

    source: str = "Adzuna"

    # Whether the salary was predicted by the provider.
    salary_is_predicted: bool = False

    @property
    def deduplication_key(self) -> str:
        return f"{self.source.lower()}:{self.external_id}"
