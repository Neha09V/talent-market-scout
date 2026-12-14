
from enum import Enum

from pydantic import BaseModel, Field


class Confidence(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class HiringOutlook(str, Enum):
    FAVOURABLE = "Favourable"
    COMPETITIVE = "Competitive"
    HARD_TO_FILL = "Hard to fill"


class MarketInsight(BaseModel):
    finding: str
    confidence: Confidence
    postings_count: int = Field(ge=0)
    evidence: str


class Recommendations(BaseModel):
    suggested_title: str
    salary_band: str | None = None
    currency: str
    pay_period: str | None = None
    top_skills: list[str]


class RunNotes(BaseModel):
    questions_asked: list[str] = Field(default_factory=list)
    answers_given: dict[str, str] = Field(default_factory=dict)
    postings_analysed: int = Field(ge=0)
    assumptions: list[str] = Field(default_factory=list)


class MarketBrief(BaseModel):
    summary: str
    insights: list[MarketInsight]
    recommendations: Recommendations
    hiring_outlook: HiringOutlook
    hiring_outlook_reason: str
    run_notes: RunNotes
