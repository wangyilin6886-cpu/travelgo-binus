
from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.common import Money, Rating



class DestinationOut(BaseModel):
    destination_id: int
    city: str
    country: str
    airport_code: str
    description: str | None
    image_url: str | None


class PopularDestinationOut(BaseModel):
    destination_id: int
    city: str
    country: str
    description: str | None
    image_url: str | None
    bookings: int


class AirlineOut(BaseModel):
    airline_id: int
    name: str
    code: str



class FlightOut(BaseModel):
    flight_id: int
    airline: str
    airline_code: str
    flight_no: str
    origin: str
    destination: str
    depart_time: datetime
    arrive_time: datetime
    price: Money
    available_seats: int


class FlightCalendarDay(BaseModel):
    day: date
    min_price: Money | None
    flights: int


class FlightDealOut(BaseModel):
    flight_id: int
    destination_id: int
    city: str
    country: str
    airport_code: str
    image_url: str | None
    price: Money
    depart_time: datetime



class HotelSearchOut(BaseModel):
    hotel_id: int
    name: str
    address: str
    star_rating: int
    image_url: str | None
    price_from: Money
    rooms_left: int


class HotelOut(BaseModel):
    hotel_id: int
    destination_id: int
    city: str
    country: str
    name: str
    address: str
    star_rating: int
    description: str | None
    image_url: str | None


class RoomAvailabilityOut(BaseModel):
    room_type_id: int
    name: str
    capacity: int
    price_per_night: Money
    total_rooms: int
    rooms_left: int



class PackageCard(BaseModel):
    package_id: int
    title: str
    description: str | None
    city: str
    country: str
    duration_days: int
    base_price: Money
    image_url: str | None
    avg_rating: Rating
    review_count: int
    people_sold: int


class ScheduleOut(BaseModel):
    schedule_id: int
    start_date: date
    end_date: date
    total_slots: int
    available_slots: int


class RatingCount(BaseModel):
    rating: int
    count: int


class PackageDetailOut(BaseModel):
    package_id: int
    title: str
    description: str | None
    itinerary: str | None
    duration_days: int
    base_price: Money
    image_url: str | None
    destination_id: int
    city: str
    country: str
    avg_rating: Rating
    review_count: int
    people_sold: int
    rating_counts: list[RatingCount]
    schedules: list[ScheduleOut]


class ReviewOut(BaseModel):
    review_id: int
    full_name: str
    rating: int
    comment: str | None
    created_at: datetime
