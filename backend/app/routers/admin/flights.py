
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.deps import DB
from app.schemas.admin import ActiveIn, AdminFlightOut, FlightIn
from app.schemas.common import Page, PageNo, PageSize
from app.services import admin_catalog_service

router = APIRouter(prefix="/flights", tags=["admin: flights"])


@router.get("", response_model=Page[AdminFlightOut])
async def list_flights(
    db: DB,
    flight_no: Annotated[str | None, Query(max_length=10)] = None,
    airline_id: int | None = None,
    day: Annotated[date | None, Query(alias="date")] = None,
    page: PageNo = 1,
    size: PageSize = 20,
):
    return await admin_catalog_service.list_flights(db, flight_no, airline_id, day, page, size)


@router.post("", response_model=AdminFlightOut, status_code=status.HTTP_201_CREATED)
async def create_flight(data: FlightIn, db: DB):
    return await admin_catalog_service.create_flight(db, data)


@router.put("/{flight_id}", response_model=AdminFlightOut)
async def update_flight(flight_id: int, data: FlightIn, db: DB):
    return await admin_catalog_service.update_flight(db, flight_id, data)


@router.patch("/{flight_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_flight_status(flight_id: int, data: ActiveIn, db: DB):
    await admin_catalog_service.set_flight_active(db, flight_id, data.is_active)


@router.delete("/{flight_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_flight(flight_id: int, db: DB):
    await admin_catalog_service.delete_flight(db, flight_id)
