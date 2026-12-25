"""Read cinema listings and reserve seats for authenticated users."""
from datetime import datetime, timezone
import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.booking import BookedSeat, Booking, Screen, Seat, Showtime, Theater
from app.models.movie import Movie
from app.models.user import User
from app.routes.auth import get_current_user
from app.schemas.booking import (
    BookingResponse, CreateBookingRequest, SeatResponse, ShowtimeResponse, TheaterResponse,
)

router = APIRouter(prefix="/api", tags=["Ticket Booking"])


@router.get("/theaters", response_model=list[TheaterResponse])
def list_theaters(db: Session = Depends(get_db)):
    rows = db.scalars(select(Theater).where(Theater.is_active.is_(True)).order_by(Theater.city, Theater.name)).all()
    return [TheaterResponse(id=row.id, name=row.name, city=row.city, address=row.address) for row in rows]


@router.get("/showtimes", response_model=list[ShowtimeResponse])
def list_showtimes(movie_id: int | None = None, theater_id: int | None = None, db: Session = Depends(get_db)):
    stmt = (select(Showtime, Movie, Screen, Theater)
            .join(Movie, Movie.id == Showtime.movie_id)
            .join(Screen, Screen.id == Showtime.screen_id)
            .join(Theater, Theater.id == Screen.theater_id)
            .where(Showtime.is_active.is_(True), Theater.is_active.is_(True), Showtime.starts_at >= datetime.now(timezone.utc).replace(tzinfo=None)))
    if movie_id is not None:
        stmt = stmt.where(Showtime.movie_id == movie_id)
    if theater_id is not None:
        stmt = stmt.where(Theater.id == theater_id)
    rows = db.execute(stmt.order_by(Showtime.starts_at)).all()
    return [ShowtimeResponse(id=s.id, movie_id=m.id, movie_title=m.title, poster_url=m.poster_url,
        theater_id=t.id, theater_name=t.name, city=t.city, screen_name=sc.name,
        starts_at=s.starts_at, price=s.price, currency=s.currency) for s, m, sc, t in rows]


@router.get("/showtimes/{showtime_id}/seats", response_model=list[SeatResponse])
def list_seats(showtime_id: int, db: Session = Depends(get_db)):
    showtime = db.get(Showtime, showtime_id)
    if not showtime or not showtime.is_active:
        raise HTTPException(404, "Showtime not found.")
    booked = set(db.scalars(select(BookedSeat.seat_id).where(BookedSeat.showtime_id == showtime_id)).all())
    seats = db.scalars(select(Seat).where(Seat.screen_id == showtime.screen_id).order_by(Seat.row_label, Seat.number)).all()
    return [SeatResponse(id=s.id, row=s.row_label, number=s.number, seat_type=s.seat_type, booked=s.id in booked) for s in seats]


def _booking_response(db: Session, booking: Booking) -> BookingResponse:
    showtime, movie, screen, theater = db.execute(
        select(Showtime, Movie, Screen, Theater).join(Movie, Movie.id == Showtime.movie_id)
        .join(Screen, Screen.id == Showtime.screen_id).join(Theater, Theater.id == Screen.theater_id)
        .where(Showtime.id == booking.showtime_id)
    ).one()
    seats = db.execute(select(Seat.row_label, Seat.number).join(BookedSeat, BookedSeat.seat_id == Seat.id)
        .where(BookedSeat.booking_id == booking.id).order_by(Seat.row_label, Seat.number)).all()
    return BookingResponse(id=booking.id, reference=booking.reference, showtime_id=showtime.id,
        movie_title=movie.title, theater_name=theater.name, screen_name=screen.name,
        starts_at=showtime.starts_at, seat_labels=[f"{r}{n}" for r, n in seats],
        total_amount=booking.total_amount, currency=showtime.currency,
        status=booking.status, created_at=booking.created_at)


@router.post("/bookings", response_model=BookingResponse, status_code=201)
def create_booking(payload: CreateBookingRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if len(set(payload.seat_ids)) != len(payload.seat_ids):
        raise HTTPException(422, "Each seat can only be selected once.")
    showtime = db.get(Showtime, payload.showtime_id)
    if not showtime or not showtime.is_active or showtime.starts_at <= datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(404, "Upcoming showtime not found.")
    seats = db.scalars(select(Seat).where(Seat.id.in_(payload.seat_ids), Seat.screen_id == showtime.screen_id).with_for_update()).all()
    if len(seats) != len(payload.seat_ids):
        raise HTTPException(400, "One or more seats do not belong to this showtime's screen.")
    booking = Booking(reference=f"CH-{secrets.token_hex(6).upper()}", user_id=current_user.id,
        showtime_id=showtime.id, total_amount=showtime.price * len(seats), status="confirmed")
    db.add(booking)
    try:
        db.flush()
        db.add_all([BookedSeat(booking_id=booking.id, showtime_id=showtime.id, seat_id=s.id, price_paid=showtime.price) for s in seats])
        db.commit()
        db.refresh(booking)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "At least one selected seat was just booked. Refresh the seat map and try again.") from exc
    return _booking_response(db, booking)


@router.get("/bookings/mine", response_model=list[BookingResponse])
def my_bookings(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    bookings = db.scalars(select(Booking).where(Booking.user_id == current_user.id).order_by(Booking.created_at.desc())).all()
    return [_booking_response(db, booking) for booking in bookings]
