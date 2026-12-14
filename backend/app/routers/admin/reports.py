
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.deps import DB
from app.schemas.report import (DashboardOut, FlightLoadRow, HotelOccupancyRow, MonthlyRevenueRow, TopCustomerRow,
                                TopDestinationRow, TopPackageRow)
from app.services import report_service

router = APIRouter(tags=["admin: reports"])

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
Month = Annotated[str, Query(pattern=MONTH_PATTERN)]


@router.get("/dashboard", response_model=DashboardOut)
async def dashboard(db: DB):
    return await report_service.dashboard(db)


@router.get("/reports/monthly-revenue", response_model=list[MonthlyRevenueRow])
async def monthly_revenue(
    month_from: Annotated[str, Query(alias="from", pattern=MONTH_PATTERN)],
    month_to: Annotated[str, Query(alias="to", pattern=MONTH_PATTERN)],
    db: DB,
):
    return await report_service.monthly_revenue(db, month_from, month_to)


@router.get("/reports/top-packages", response_model=list[TopPackageRow])
async def top_packages(db: DB, limit: Annotated[int, Query(ge=1, le=20)] = 5):
    return await report_service.top_packages(db, limit)


@router.get("/reports/top-destinations", response_model=list[TopDestinationRow])
async def top_destinations(db: DB, limit: Annotated[int, Query(ge=1, le=20)] = 5):
    return await report_service.top_destinations(db, limit)


@router.get("/reports/flight-load", response_model=list[FlightLoadRow])
async def flight_load(date_from: datetime, date_to: datetime, db: DB):
    return await report_service.flight_load(db, date_from, date_to)


@router.get("/reports/hotel-occupancy", response_model=list[HotelOccupancyRow])
async def hotel_occupancy(month: Month, db: DB):
    return await report_service.hotel_occupancy(db, month)


@router.get("/reports/top-customers", response_model=list[TopCustomerRow])
async def top_customers(db: DB, limit: Annotated[int, Query(ge=1, le=50)] = 10):
    return await report_service.top_customers(db, limit)
