
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, PastDate, StringConstraints

from app.schemas.common import Money



class TravelerIn(BaseModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    passport_no: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=5, max_length=20)]
    date_of_birth: PastDate


class FlightItemIn(BaseModel):
    flight_id: int


class HotelItemIn(BaseModel):
    room_type_id: int
    check_in: date
    check_out: date
    num_rooms: int = Field(ge=1, le=10)


class PackageItemIn(BaseModel):
    schedule_id: int


class BookingCreate(BaseModel):
    flights: list[FlightItemIn] = []
    hotels: list[HotelItemIn] = []
    packages: list[PackageItemIn] = []
    travelers: list[TravelerIn] = Field(min_length=1, max_length=9)


class PaymentCreate(BaseModel):
    method: Literal["card", "ewallet", "transfer"]
    result: Literal["success", "failed"] = "success"



class BookingOut(BaseModel):
    booking_id: int
    booking_code: str
    status: str
    total_amount: Money
    created_at: datetime



def split_csv(value):
    if isinstance(value, str):
        return value.split(",") if value else []
    return value


class MyBookingItem(BaseModel):
    booking_id: int
    booking_code: str
    created_at: datetime
    status: str
    total_amount: Money
    item_types: Annotated[list[str], BeforeValidator(split_csv)]
    trip_start: date
    trip_end: date
    travelers: int



class FlightLine(BaseModel):
    flight_id: int
    flight_no: str
    airline: str
    origin: str
    destination: str
    depart_time: datetime
    arrive_time: datetime
    num_passengers: int
    subtotal: Money


class HotelLine(BaseModel):
    hotel_id: int
    hotel_name: str
    room_type: str
    check_in: date
    check_out: date
    num_rooms: int
    subtotal: Money


class PackageLine(BaseModel):
    schedule_id: int
    package_id: int
    title: str
    start_date: date
    end_date: date
    num_people: int
    subtotal: Money
    can_review: bool


class TravelerOut(BaseModel):
    full_name: str
    passport_no: str
    date_of_birth: date


class PaymentOut(BaseModel):
    payment_id: int
    method: str
    status: str
    amount: Money
    paid_at: datetime


class BookingDetailOut(BookingOut):
    can_cancel: bool
    flights: list[FlightLine]
    hotels: list[HotelLine]
    packages: list[PackageLine]
    travelers: list[TravelerOut]
    payments: list[PaymentOut]



class ReviewCreate(BaseModel):
    package_id: int
    rating: int = Field(ge=1, le=5)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None


class ReviewCreated(BaseModel):
    review_id: int
