
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.deps import DB, AdminUser
from app.schemas.admin import AdminBookingDetail, AdminBookingItem, BookingStatusIn
from app.schemas.common import Page, PageNo, PageSize
from app.services import admin_booking_service

router = APIRouter(prefix="/bookings", tags=["admin: bookings"])


def booking_filters(
    booking_status: Annotated[Literal["pending", "confirmed", "completed", "cancelled"] | None,
                              Query(alias="status")] = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> dict:
    return admin_booking_service.build_filters(booking_status, date_from, date_to, q)


Filters = Annotated[dict, Depends(booking_filters)]


@router.get("", response_model=Page[AdminBookingItem])
async def list_bookings(filters: Filters, db: DB, page: PageNo = 1, size: PageSize = 20):
    return await admin_booking_service.list_bookings(db, filters, page, size)


@router.get("/export.csv")
async def export_bookings(filters: Filters, db: DB):
    content = await admin_booking_service.export_bookings_csv(db, filters)
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="bookings.csv"'},
    )


@router.get("/{booking_id}", response_model=AdminBookingDetail)
async def get_booking(booking_id: int, admin: AdminUser, db: DB):
    return await admin_booking_service.get_booking(db, admin, booking_id)


@router.patch("/{booking_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_booking_status(booking_id: int, data: BookingStatusIn, db: DB):
    await admin_booking_service.set_booking_status(db, booking_id, data.status)
