
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, NaiveDatetime, StringConstraints

from app.schemas.booking import BookingDetailOut, split_csv
from app.schemas.catalog import AirlineOut, ScheduleOut
from app.schemas.common import Money



Name50 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Name100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Name150 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Name255 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None
ImageUrl = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None



AirportCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")]
AirlineCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{2}$")]
FlightNo = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{2}\d{1,4}$")]

Price = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class ActiveIn(BaseModel):
    is_active: bool



class DestinationIn(BaseModel):
    city: Name100
    country: Name100
    airport_code: AirportCode
    description: Description = None
    image_url: ImageUrl = None



class AirlineIn(BaseModel):
    name: Name100
    code: AirlineCode


class AdminAirlineOut(AirlineOut):
    flight_count: int



class FlightIn(BaseModel):
    airline_id: int
    flight_no: FlightNo
    origin_id: int
    dest_id: int
    depart_time: NaiveDatetime
    arrive_time: NaiveDatetime
    price: Price
    total_seats: int = Field(ge=1, le=900)


class AdminFlightOut(BaseModel):
    flight_id: int
    airline_id: int
    airline_code: str
    flight_no: str
    origin_id: int
    dest_id: int
    origin: str
    destination: str
    depart_time: datetime
    arrive_time: datetime
    price: Money
    total_seats: int
    available_seats: int
    seats_sold: int
    is_active: bool



class HotelIn(BaseModel):
    destination_id: int
    name: Name150
    address: Name255
    star_rating: int = Field(ge=1, le=5)
    description: Description = None
    image_url: ImageUrl = None


class AdminHotelItem(BaseModel):
    hotel_id: int
    name: str
    destination_id: int
    city: str
    star_rating: int
    room_type_count: int
    is_active: bool


class RoomTypeIn(BaseModel):
    name: Name50
    capacity: int = Field(ge=1, le=10)
    price_per_night: Price
    total_rooms: int = Field(ge=1, le=500)


class RoomTypeOut(BaseModel):
    room_type_id: int
    name: str
    capacity: int
    price_per_night: Money
    total_rooms: int


class AdminHotelDetail(BaseModel):
    hotel_id: int
    destination_id: int
    name: str
    address: str
    star_rating: int
    description: str | None
    image_url: str | None
    is_active: bool
    room_types: list[RoomTypeOut]



class PackageIn(BaseModel):
    destination_id: int
    title: Name150
    description: Description = None
    itinerary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)] | None = None
    duration_days: int = Field(ge=1, le=30)
    base_price: Price
    image_url: ImageUrl = None


class AdminPackageItem(BaseModel):
    package_id: int
    title: str
    destination_id: int
    city: str
    duration_days: int
    base_price: Money
    image_url: str | None
    schedule_count: int
    is_active: bool


class AdminPackageDetail(BaseModel):
    package_id: int
    destination_id: int
    title: str
    description: str | None
    itinerary: str | None
    duration_days: int
    base_price: Money
    image_url: str | None
    is_active: bool
    schedules: list[ScheduleOut]


class ScheduleIn(BaseModel):
    start_date: date
    end_date: date
    total_slots: int = Field(ge=1, le=500)



class UploadOut(BaseModel):
    url: str



class AdminBookingItem(BaseModel):
    booking_id: int
    booking_code: str
    customer_name: str
    customer_email: str
    created_at: datetime
    status: str
    total_amount: Money
    item_types: Annotated[list[str], BeforeValidator(split_csv)]


class CustomerOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone: str | None


class AdminBookingDetail(BookingDetailOut):
    customer: CustomerOut


class BookingStatusIn(BaseModel):
    status: Literal["confirmed", "completed"]



class AdminUserItem(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone: str | None
    role: str
    is_active: bool
    created_at: datetime
    booking_count: int


class AdminUserBooking(BaseModel):
    booking_id: int
    booking_code: str
    created_at: datetime
    status: str
    total_amount: Money


class AdminUserDetail(BaseModel):
    user_id: int
    full_name: str
    email: str
    phone: str | None
    role: str
    is_active: bool
    created_at: datetime
    bookings: list[AdminUserBooking]



class AdminReviewItem(BaseModel):
    review_id: int
    package_id: int
    package_title: str
    user_id: int
    full_name: str
    rating: int
    comment: str | None
    created_at: datetime
