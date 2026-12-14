
from pydantic import BaseModel, Field


class SearchPlan(BaseModel):
    """Structured plan for discovering relevant job postings."""

    search_titles: list[str] = Field(
        min_length=1,
        description="Relevant job title variations"
    )

    location: str
    date_range_days: int = Field(default=30, ge=1, le=365)

    target_postings: int = Field(default=50, ge=10, le=200)

    keywords: list[str] = Field(default_factory=list)

    broadened: bool = False
    broadening_reason: str | None = None
