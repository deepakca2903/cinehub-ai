"""Schemas for movie reviews and sentiment analysis."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ReviewCreate(BaseModel):
    review_text: str = Field(min_length=5, max_length=2000)

    @field_validator("review_text")
    @classmethod
    def clean_review(cls, value: str) -> str:
        result = value.strip()
        if len(result) < 5:
            raise ValueError("Review must contain at least 5 characters.")
        return result


class ReviewItem(BaseModel):
    id: int
    movie_id: int
    user_name: str
    review_text: str
    sentiment: Literal["positive", "negative", "neutral"]
    sentiment_summary: str
    created_at: datetime
    is_mine: bool = False


class ReviewListResponse(BaseModel):
    movie_id: int
    movie_title: str
    total_reviews: int
    sentiment_counts: dict[str, int]
    audience_summary: str | None
    reviews: list[ReviewItem]


class ReviewAnalysisResponse(BaseModel):
    status: str = "ok"
    review: ReviewItem
