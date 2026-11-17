# =====================================================================
# routers/admin/flights.py —— 后台：航班管理（views/admin/Flights.vue 的 Flights 标签页）
#
# 地址前缀 /api/admin/flights。管理员权限在总路由上统一检查（routers/admin/__init__.py）。
# 逻辑在 services/admin_catalog_service.py 的「航班」部分。
# =====================================================================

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
    # 三个筛选条件都可选：默认值 None 表示「不筛」
    flight_no: Annotated[str | None, Query(max_length=10)] = None,  # 模糊匹配，GA8 能找到 GA874
    airline_id: int | None = None,
    # 参数名 date 和 Python 的 date 类型同名，所以函数里叫 day，用 alias 告诉 FastAPI 地址里写的是 date
    day: Annotated[date | None, Query(alias="date")] = None,
    page: PageNo = 1,
    size: PageSize = 20,
):
    """航班列表（含已飞过、已停用的），按起飞时间排，分页。每行带已售座位 seats_sold。"""
    return await admin_catalog_service.list_flights(db, flight_no, airline_id, day, page, size)


@router.post("", response_model=AdminFlightOut, status_code=status.HTTP_201_CREATED)
async def create_flight(data: FlightIn, db: DB):
    """新增航班，返回 201 和新航班（剩余座位 = 总座位）。
    起飞时间已过、航班号和航司对不上 400；同一航班号同一起飞时间已有一班 409；
    到达早于起飞、出发地等于目的地由数据库 CHECK 约束拒绝，400。"""
    return await admin_catalog_service.create_flight(db, data)


@router.put("/{flight_id}", response_model=AdminFlightOut)
async def update_flight(flight_id: int, data: FlightIn, db: DB):
    """修改航班，返回修改后的那一行。改总座位时剩余座位由触发器跟着调整；改得比已售还少 400。"""
    return await admin_catalog_service.update_flight(db, flight_id, data)


# PATCH 和 PUT 的区别：PUT 是整行替换（要发全部字段），PATCH 只改一部分（这里只改 is_active）
@router.patch("/{flight_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_flight_status(flight_id: int, data: ActiveIn, db: DB):
    """停用或启用，请求体 {"is_active": false}，成功 204。"""
    await admin_catalog_service.set_flight_active(db, flight_id, data.is_active)


@router.delete("/{flight_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_flight(flight_id: int, db: DB):
    """删除，成功 204。被订过的航班 409，提示改用停用。"""
    await admin_catalog_service.delete_flight(db, flight_id)
