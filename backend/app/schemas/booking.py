"""Schemas for cinema inventory and bookings."""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class TheaterResponse(BaseModel):
    id: int
    name: str
    city: str
    address: str


class ShowtimeResponse(BaseModel):
    id: int
    movie_id: int
    movie_title: str
    poster_url: str | None
    theater_id: int
    theater_name: str
    city: str
    screen_name: str
    starts_at: datetime
    price: Decimal
    currency: str


class SeatResponse(BaseModel):
    id: int
    row: str
    number: int
    seat_type: str
    booked: bool


class CreateBookingRequest(BaseModel):
    showtime_id: int
    seat_ids: list[int] = Field(min_length=1, max_length=10)


class BookingResponse(BaseModel):
    id: int
    reference: str
    showtime_id: int
    movie_title: str
    theater_name: str
    screen_name: str
    starts_at: datetime
    seat_labels: list[str]
    total_amount: Decimal
    currency: str
    status: str
    created_at: datetime
