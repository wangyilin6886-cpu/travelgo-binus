# =====================================================================
# routers/admin/airlines.py —— 后台：航空公司管理（views/admin/Flights.vue 的 Airlines 标签页）
#
# 地址前缀 /api/admin/airlines。管理员权限在总路由上统一检查（routers/admin/__init__.py）。
# 逻辑在 services/admin_catalog_service.py。
# =====================================================================

from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import AdminAirlineOut, AirlineIn
from app.schemas.catalog import AirlineOut
from app.services import admin_catalog_service

router = APIRouter(prefix="/airlines", tags=["admin: airlines"])


@router.get("", response_model=list[AdminAirlineOut])
async def list_airlines(db: DB):
    """全部航空公司，每家带航班数 flight_count。"""
    return await admin_catalog_service.list_airlines(db)


# 新增和修改返回的是「这一行」本身（airline_id、name、code），不带航班数：
# 前端保存成功后会重新拉一次列表，航班数从列表里来
@router.post("", response_model=AirlineOut, status_code=status.HTTP_201_CREATED)
async def create_airline(data: AirlineIn, db: DB):
    """新增航空公司。二字码已被占用时 409。"""
    return await admin_catalog_service.create_airline(db, data)


@router.put("/{airline_id}", response_model=AirlineOut)
async def update_airline(airline_id: int, data: AirlineIn, db: DB):
    """修改名称或二字码。不存在 404；二字码重复 409。"""
    return await admin_catalog_service.update_airline(db, airline_id, data)


@router.delete("/{airline_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_airline(airline_id: int, db: DB):
    """删除，成功 204。还有航班时 409。"""
    await admin_catalog_service.delete_airline(db, airline_id)
