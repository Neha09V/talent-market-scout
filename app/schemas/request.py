
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class HiringRequest(BaseModel):
    """Validated input supplied by a hiring manager."""

    model_config = ConfigDict(extra="forbid")

    role: str = Field(
        min_length=2,
        description="Job role to research"
    )
    location: str = Field(
        min_length=2,
        description="Hiring location"
    )
    seniority: str | None = None

    work_mode: Literal[
        "remote", "hybrid", "onsite", "any"
    ] = "any"

    currency: str = "INR"

    target_postings: int = Field(
        default=50,
        ge=10,
        le=200
    )

    date_range_days: int = Field(
        default=30,
        ge=1,
        le=365
    )

    details: str | None = None

    @field_validator("role", "location", "currency")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty")
        return value
