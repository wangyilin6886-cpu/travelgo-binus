
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

from app.schemas.common import Money, Rating

Percent = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]



class DashboardCards(BaseModel):
    bookings_today: int
    revenue_this_month: Money
    customers: int
    pending_bookings: int


class MonthlyRevenueRow(BaseModel):
    month: str
    flights: Money
    hotels: Money
    packages: Money
    total: Money


class RevenueMix(BaseModel):
    flights: Money
    hotels: Money
    packages: Money


class LatestBooking(BaseModel):
    booking_id: int
    booking_code: str
    customer_name: str
    status: str
    total_amount: Money
    created_at: datetime


class LowStockItem(BaseModel):
    kind: str
    ref_id: int
    item: str
    left_count: int


class DashboardOut(BaseModel):
    cards: DashboardCards
    monthly_revenue: list[MonthlyRevenueRow]
    revenue_mix: RevenueMix
    latest_bookings: list[LatestBooking]
    low_stock: list[LowStockItem]



class TopPackageRow(BaseModel):
    package_id: int
    title: str
    city: str
    people_sold: int
    revenue: Money
    avg_rating: Rating


class TopDestinationRow(BaseModel):
    destination_id: int
    city: str
    country: str
    bookings: int


class FlightLoadRow(BaseModel):
    flight_id: int
    flight_no: str
    origin: str
    destination: str
    depart_time: datetime
    total_seats: int
    seats_sold: int
    load_factor_pct: Percent


class HotelOccupancyRow(BaseModel):
    hotel_id: int
    name: str
    room_nights_available: int
    room_nights_sold: int
    occupancy_pct: Percent


class TopCustomerRow(BaseModel):
    user_id: int
    full_name: str
    bookings: int
    spent: Money
    spend_rank: int
