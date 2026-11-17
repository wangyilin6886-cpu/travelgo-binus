# =====================================================================
# routers/admin/reports.py —— 后台：Dashboard 和报表（页面 views/admin/Dashboard.vue、Reports.vue）
#
# 地址：/api/admin/dashboard，以及 /api/admin/reports/… 下的 6 个报表。
# 每个接口对应 database/report_queries.sql 的一条查询，逻辑在 services/report_service.py。
# 管理员权限在总路由上统一检查（routers/admin/__init__.py）。
# =====================================================================

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.deps import DB
from app.schemas.report import (DashboardOut, FlightLoadRow, HotelOccupancyRow, MonthlyRevenueRow, TopCustomerRow,
                                TopDestinationRow, TopPackageRow)
from app.services import report_service

router = APIRouter(tags=["admin: reports"])

# 月份参数的格式：4 位年份 + 横线 + 01 到 12，如 2026-07。
# (0[1-9]|1[0-2]) 的意思是「0 后面跟 1–9」或者「1 后面跟 0–2」，13 月、00 月都过不了
MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
Month = Annotated[str, Query(pattern=MONTH_PATTERN)]


@router.get("/dashboard", response_model=DashboardOut)
async def dashboard(db: DB):
    """Dashboard 的全部数据，一次返回：统计卡片、近 12 个月收入、收入构成、最新 5 单、低库存。"""
    return await report_service.dashboard(db)


@router.get("/reports/monthly-revenue", response_model=list[MonthlyRevenueRow])
async def monthly_revenue(
    # from 是 Python 的关键字（from ... import），不能当参数名，所以叫 month_from，用 alias 对上地址里的 ?from=
    month_from: Annotated[str, Query(alias="from", pattern=MONTH_PATTERN)],
    month_to: Annotated[str, Query(alias="to", pattern=MONTH_PATTERN)],
    db: DB,
):
    """按产品类型的月收入（Q12），每月一行，没收入的月份是 0。"""
    return await report_service.monthly_revenue(db, month_from, month_to)


@router.get("/reports/top-packages", response_model=list[TopPackageRow])
async def top_packages(db: DB, limit: Annotated[int, Query(ge=1, le=20)] = 5):
    """畅销套餐（Q13），按售出人数排。"""
    return await report_service.top_packages(db, limit)


@router.get("/reports/top-destinations", response_model=list[TopDestinationRow])
async def top_destinations(db: DB, limit: Annotated[int, Query(ge=1, le=20)] = 5):
    """热门目的地（Q14），按有效订单数排。"""
    return await report_service.top_destinations(db, limit)


@router.get("/reports/flight-load", response_model=list[FlightLoadRow])
async def flight_load(date_from: datetime, date_to: datetime, db: DB):
    """航班满座率（Q15）：起飞时间在这段时间内的航班，按满座率从高到低。两个时间都必填。"""
    return await report_service.flight_load(db, date_from, date_to)


@router.get("/reports/hotel-occupancy", response_model=list[HotelOccupancyRow])
async def hotel_occupancy(month: Month, db: DB):
    """某个月每家酒店的入住率（Q16）。"""
    return await report_service.hotel_occupancy(db, month)


@router.get("/reports/top-customers", response_model=list[TopCustomerRow])
async def top_customers(db: DB, limit: Annotated[int, Query(ge=1, le=50)] = 10):
    """客户消费排行（Q19，窗口函数 RANK）。"""
    return await report_service.top_customers(db, limit)
