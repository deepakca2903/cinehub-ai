"""Movie review submission, sentiment analysis, and audience summaries."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.movie import Movie
from app.models.review import MovieReview, MovieReviewSummary
from app.models.user import User
from app.routes.auth import get_current_user
from app.schemas.reviews import ReviewAnalysisResponse, ReviewCreate, ReviewItem, ReviewListResponse
from app.services.ai_service import AIServiceConfigError, AIServiceError
from app.services.review_service import analyze_review, summarize_reviews

router = APIRouter(prefix="/api/movies/{movie_id}/reviews", tags=["Movie Reviews"])


@router.get("", response_model=ReviewListResponse)
def get_movie_reviews(movie_id: int, db: Session = Depends(get_db)) -> ReviewListResponse:
    movie = db.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(404, "Movie not found.")
    rows = db.execute(select(MovieReview, User.name).join(User, User.id == MovieReview.user_id)
                      .where(MovieReview.movie_id == movie_id)
                      .order_by(MovieReview.created_at.desc()).limit(100)).all()
    counts = {sentiment: int(db.scalar(select(func.count()).select_from(MovieReview).where(
        MovieReview.movie_id == movie_id, MovieReview.sentiment == sentiment)) or 0)
        for sentiment in ("positive", "negative", "neutral")}
    reviews = [ReviewItem(id=r.id, movie_id=r.movie_id, user_name=name, review_text=r.review_text,
                          sentiment=r.sentiment, sentiment_summary=r.sentiment_summary,
                          created_at=r.created_at) for r, name in rows]
    cached_summary = db.get(MovieReviewSummary, movie_id)
    audience_summary = cached_summary.summary if cached_summary else None
    return ReviewListResponse(movie_id=movie_id, movie_title=movie.title,
        total_reviews=sum(counts.values()), sentiment_counts=counts,
        audience_summary=audience_summary, reviews=reviews)


@router.post("", response_model=ReviewAnalysisResponse, status_code=201)
def upsert_movie_review(movie_id: int, payload: ReviewCreate, db: Session = Depends(get_db),
                        current_user: User = Depends(get_current_user)) -> ReviewAnalysisResponse:
    movie = db.get(Movie, movie_id)
    if movie is None or not movie.is_available:
        raise HTTPException(404, "Available movie not found.")
    sentiment, summary = analyze_review(payload.review_text)
    review = db.scalar(select(MovieReview).where(MovieReview.user_id == current_user.id,
                                                 MovieReview.movie_id == movie_id))
    if review is None:
        review = MovieReview(user_id=current_user.id, movie_id=movie_id,
                             review_text=payload.review_text, sentiment=sentiment,
                             sentiment_summary=summary)
        db.add(review)
    else:
        review.review_text = payload.review_text
        review.sentiment = sentiment
        review.sentiment_summary = summary
    db.commit()
    db.refresh(review)
    recent = db.execute(select(MovieReview.sentiment, MovieReview.review_text)
                        .where(MovieReview.movie_id == movie_id)
                        .order_by(MovieReview.created_at.desc()).limit(25)).all()
    try:
        summary_text = summarize_reviews(movie.title, [(sentiment, text) for sentiment, text in recent])
        cached_summary = db.get(MovieReviewSummary, movie_id)
        if cached_summary is None:
            cached_summary = MovieReviewSummary(movie_id=movie_id, summary=summary_text)
            db.add(cached_summary)
        else:
            cached_summary.summary = summary_text
        db.commit()
    except (AIServiceConfigError, AIServiceError):
        # Keep the successfully saved review even if the optional aggregate call fails.
        db.rollback()
    return ReviewAnalysisResponse(review=ReviewItem(id=review.id, movie_id=movie_id,
        user_name=current_user.name, review_text=review.review_text, sentiment=review.sentiment,
        sentiment_summary=review.sentiment_summary, created_at=review.created_at, is_mine=True))
