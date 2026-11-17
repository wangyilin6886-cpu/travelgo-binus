# =====================================================================
# routers/admin/hotels.py —— 后台：酒店和房型（页面 views/admin/Hotels.vue、HotelEdit.vue）
#
# 这个路由没有统一前缀：酒店的地址在 /api/admin/hotels 下，房型的修改、删除在 /api/admin/room-types 下
# （房型有自己的编号，改它不需要知道是哪家酒店），所以每个地址写全。
# 管理员权限在总路由上统一检查（routers/admin/__init__.py）。逻辑在 services/admin_catalog_service.py。
# =====================================================================

from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import ActiveIn, AdminHotelDetail, AdminHotelItem, HotelIn, RoomTypeIn, RoomTypeOut
from app.services import admin_catalog_service

router = APIRouter(tags=["admin: hotels"])


# ---------- 酒店 ----------

@router.get("/hotels", response_model=list[AdminHotelItem])
async def list_hotels(db: DB):
    """全部酒店（包括停用的），带城市名和房型数。不分页：酒店数量不多。"""
    return await admin_catalog_service.list_hotels(db)


@router.post("/hotels", response_model=AdminHotelDetail, status_code=status.HTTP_201_CREATED)
async def create_hotel(data: HotelIn, db: DB):
    """新增酒店，返回 201 和酒店详情（房型列表为空）。前端拿到 hotel_id 后跳到编辑页加房型。"""
    return await admin_catalog_service.create_hotel(db, data)


@router.get("/hotels/{hotel_id}", response_model=AdminHotelDetail)
async def get_hotel(hotel_id: int, db: DB):
    """酒店详情 + 全部房型（编辑页用）。"""
    return await admin_catalog_service.get_admin_hotel(db, hotel_id)


@router.put("/hotels/{hotel_id}", response_model=AdminHotelDetail)
async def update_hotel(hotel_id: int, data: HotelIn, db: DB):
    """修改酒店信息，返回修改后的详情。"""
    return await admin_catalog_service.update_hotel(db, hotel_id, data)


@router.patch("/hotels/{hotel_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_hotel_status(hotel_id: int, data: ActiveIn, db: DB):
    """停用或启用，成功 204。"""
    await admin_catalog_service.set_hotel_active(db, hotel_id, data.is_active)


# ---------- 房型 ----------

@router.post("/hotels/{hotel_id}/room-types", response_model=RoomTypeOut, status_code=status.HTTP_201_CREATED)
async def create_room_type(hotel_id: int, data: RoomTypeIn, db: DB):
    """给酒店加一种房型。酒店不存在 404；同一酒店房型重名 409。"""
    return await admin_catalog_service.create_room_type(db, hotel_id, data)


@router.put("/room-types/{room_type_id}", response_model=RoomTypeOut)
async def update_room_type(room_type_id: int, data: RoomTypeIn, db: DB):
    """修改房型。总间数改得比今后某一晚已订出去的还少时 400，提示是哪一晚。"""
    return await admin_catalog_service.update_room_type(db, room_type_id, data)


@router.delete("/room-types/{room_type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_room_type(room_type_id: int, db: DB):
    """删除房型，成功 204。被订过时 409。"""
    await admin_catalog_service.delete_room_type(db, room_type_id)
