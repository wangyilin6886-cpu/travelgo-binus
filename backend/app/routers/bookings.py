
from typing import Annotated, Literal

from fastapi import APIRouter, Query, status

from app.core.deps import DB, CurrentUser
from app.schemas.booking import BookingCreate, BookingDetailOut, BookingOut, MyBookingItem, PaymentCreate
from app.schemas.common import Page, PageNo, PageSize
from app.services import booking_service

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
async def create_booking(data: BookingCreate, user: CurrentUser, db: DB):
    return await booking_service.create_booking(db, user, data)


@router.get("/my", response_model=Page[MyBookingItem])
async def my_bookings(
    user: CurrentUser,
    db: DB,
    booking_status: Annotated[Literal["pending", "confirmed", "completed", "cancelled"] | None,
                              Query(alias="status")] = None,
    page: PageNo = 1,
    size: PageSize = 10,
):
    return await booking_service.my_bookings(db, user, booking_status, page, size)


@router.get("/{booking_id}", response_model=BookingDetailOut)
async def booking_detail(booking_id: int, user: CurrentUser, db: DB):
    return await booking_service.get_booking_detail(db, user, booking_id)


@router.post("/{booking_id}/payments", response_model=BookingOut)
async def pay(booking_id: int, data: PaymentCreate, user: CurrentUser, db: DB):
    return await booking_service.pay_booking(db, user, booking_id, data)


@router.post("/{booking_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel(booking_id: int, user: CurrentUser, db: DB):
    await booking_service.cancel_booking(db, user, booking_id)
