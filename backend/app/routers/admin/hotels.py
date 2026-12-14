
from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import ActiveIn, AdminHotelDetail, AdminHotelItem, HotelIn, RoomTypeIn, RoomTypeOut
from app.services import admin_catalog_service

router = APIRouter(tags=["admin: hotels"])



@router.get("/hotels", response_model=list[AdminHotelItem])
async def list_hotels(db: DB):
    return await admin_catalog_service.list_hotels(db)


@router.post("/hotels", response_model=AdminHotelDetail, status_code=status.HTTP_201_CREATED)
async def create_hotel(data: HotelIn, db: DB):
    return await admin_catalog_service.create_hotel(db, data)


@router.get("/hotels/{hotel_id}", response_model=AdminHotelDetail)
async def get_hotel(hotel_id: int, db: DB):
    return await admin_catalog_service.get_admin_hotel(db, hotel_id)


@router.put("/hotels/{hotel_id}", response_model=AdminHotelDetail)
async def update_hotel(hotel_id: int, data: HotelIn, db: DB):
    return await admin_catalog_service.update_hotel(db, hotel_id, data)


@router.patch("/hotels/{hotel_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_hotel_status(hotel_id: int, data: ActiveIn, db: DB):
    await admin_catalog_service.set_hotel_active(db, hotel_id, data.is_active)



@router.post("/hotels/{hotel_id}/room-types", response_model=RoomTypeOut, status_code=status.HTTP_201_CREATED)
async def create_room_type(hotel_id: int, data: RoomTypeIn, db: DB):
    return await admin_catalog_service.create_room_type(db, hotel_id, data)


@router.put("/room-types/{room_type_id}", response_model=RoomTypeOut)
async def update_room_type(room_type_id: int, data: RoomTypeIn, db: DB):
    return await admin_catalog_service.update_room_type(db, room_type_id, data)


@router.delete("/room-types/{room_type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_room_type(room_type_id: int, db: DB):
    await admin_catalog_service.delete_room_type(db, room_type_id)
