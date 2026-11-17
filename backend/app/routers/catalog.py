# =====================================================================
# routers/catalog.py —— 前台查询的 14 个接口（都不需要登录）
#
# 对应开发文档第 8 节「前台查询」，前端调用方在 frontend/src/api/catalog.js。
# 这里只做三件事：定义地址、声明参数和校验规则、调用 services/catalog_service.py。
#
# 参数从哪来：
#   路径里的 {hotel_id}            → 同名的函数参数（路径参数）
#   地址 ? 后面的 check_in=...     → 其余的简单类型参数（查询参数）
# FastAPI 会按参数类型自动转换和校验：hotel_id: int 收到 "abc" 返回 422；
# check_in: date 收到 "05/11/2026" 也返回 422。
#
# Annotated[int, Query(ge=1, le=9)]：附加的校验规则。ge = 大于等于，le = 小于等于。
# 参数有默认值（= 8）就是可选的，没有默认值就是必填的，缺了返回 422。
# =====================================================================

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.core.deps import DB
from app.schemas.catalog import (AirlineOut, DestinationOut, FlightCalendarDay, FlightDealOut, FlightOut,
                                 HotelOut, HotelSearchOut, PackageCard, PackageDetailOut,
                                 PopularDestinationOut, ReviewOut, RoomAvailabilityOut)
from app.schemas.common import Page, PageNo, PageSize
from app.services import catalog_service

# 这一组接口的地址不共用更长的前缀（/destinations、/flights、/hotels……），所以 prefix 只写 /api
router = APIRouter(prefix="/api", tags=["catalog"])


# ---------- 目的地、航空公司 ----------

@router.get("/destinations", response_model=list[DestinationOut])
async def destinations(db: DB):
    return await catalog_service.list_destinations(db)


# 注意路由的先后：如果以后加了 /destinations/{destination_id}，它必须写在这一条的后面，
# 否则 "popular" 会被当成 destination_id 去匹配（见下面 /packages/featured 的说明）
@router.get("/destinations/popular", response_model=list[PopularDestinationOut])
async def popular_destinations(db: DB, limit: Annotated[int, Query(ge=1, le=20)] = 8):
    return await catalog_service.popular_destinations(db, limit)


@router.get("/airlines", response_model=list[AirlineOut])
async def airlines(db: DB):
    return await catalog_service.list_airlines(db)


# ---------- 航班 ----------

@router.get("/flights/search", response_model=list[FlightOut])
async def search_flights(
    db: DB,
    origin_id: int,
    dest_id: int,
    # 参数名 date 和 Python 的 date 类型同名，所以函数里叫 day，用 alias 告诉 FastAPI 地址里写的是 date
    day: Annotated[date, Query(alias="date")],
    passengers: Annotated[int, Query(ge=1, le=9)] = 1,  # 一个订单最多 9 位旅客（schemas 下单时也是 9）
    # 列表参数：地址里写 ?airline_ids=1&airline_ids=3，收到 [1, 3]。列表类型必须显式写 Query()，
    # 否则 FastAPI 会以为它在请求体里
    airline_ids: Annotated[list[int] | None, Query()] = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    # Literal：只接受这两个值，传别的返回 422
    sort: Literal["price", "depart"] = "price",
):
    """报告 Q1。前端目前只传前四个参数，筛选和排序在浏览器里做；其余参数按开发文档保留。"""
    return await catalog_service.search_flights(
        db, origin_id, dest_id, day, passengers, airline_ids, min_price, max_price, sort)


@router.get("/flights/calendar", response_model=list[FlightCalendarDay])
async def flight_calendar(
    db: DB,
    origin_id: int,
    dest_id: int,
    day: Annotated[date, Query(alias="date")],
    passengers: Annotated[int, Query(ge=1, le=9)] = 1,
):
    """报告 Q20：机票结果页顶部的低价日历。以 date 为中心的连续 7 天（不早于今天），每天能订的最低价。"""
    return await catalog_service.flight_calendar(db, origin_id, dest_id, day, passengers)


@router.get("/flights/deals", response_model=list[FlightDealOut])
async def flight_deals(db: DB, origin_id: int, limit: Annotated[int, Query(ge=1, le=20)] = 6):
    """报告 Q21：首页「特价机票」。从 origin_id 出发，每个目的地最便宜的一班，便宜的在前。"""
    return await catalog_service.flight_deals(db, origin_id, limit)


# 路由按写的顺序匹配：/flights/search、/flights/calendar、/flights/deals 都要写在 /flights/{flight_id} 前面。
# 反过来的话，访问 /flights/search 会先匹配到 {flight_id}，"search" 转不成 int，直接返回 422
@router.get("/flights/{flight_id}", response_model=FlightOut)
async def flight_detail(flight_id: int, db: DB):
    return await catalog_service.get_flight(db, flight_id)


# ---------- 酒店 ----------

@router.get("/hotels/search", response_model=list[HotelSearchOut])
async def search_hotels(
    db: DB,
    destination_id: int,
    check_in: date,
    check_out: date,
    rooms: Annotated[int, Query(ge=1, le=10)] = 1,
    guests: Annotated[int, Query(ge=1, le=9)] = 1,  # 开发文档没有，前端补的：要能住下这么多人
    min_star: Annotated[int | None, Query(ge=1, le=5)] = None,
):
    """报告 Q2：只返回有空房、能住下的酒店。日期不合理返回 400。"""
    return await catalog_service.search_hotels(db, destination_id, check_in, check_out, rooms, guests, min_star)


@router.get("/hotels/{hotel_id}", response_model=HotelOut)
async def hotel_detail(hotel_id: int, db: DB):
    return await catalog_service.get_hotel(db, hotel_id)


@router.get("/hotels/{hotel_id}/rooms", response_model=list[RoomAvailabilityOut])
async def hotel_rooms(hotel_id: int, check_in: date, check_out: date, db: DB):
    """报告 Q3：每种房型在这几晚的剩余间数。"""
    return await catalog_service.hotel_rooms(db, hotel_id, check_in, check_out)


# ---------- 套餐 ----------

# response_model=Page[PackageCard]：返回 {"items": [套餐卡片…], "total", "page", "size"}
@router.get("/packages", response_model=Page[PackageCard])
async def packages(
    db: DB,
    destination_id: int | None = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    min_days: Annotated[int | None, Query(ge=1)] = None,
    max_days: Annotated[int | None, Query(ge=1)] = None,
    sort: Literal["rating", "price", "sales"] = "rating",
    page: PageNo = 1,
    size: PageSize = 20,
):
    """报告 Q4：套餐列表，筛选条件都可选。"""
    return await catalog_service.list_packages(
        db, destination_id, min_price, max_price, min_days, max_days, sort, page, size)


# 和 /flights/search 同样的道理：/packages/featured 必须写在 /packages/{package_id} 前面
@router.get("/packages/featured", response_model=list[PackageCard])
async def featured_packages(db: DB, limit: Annotated[int, Query(ge=1, le=20)] = 6):
    return await catalog_service.featured_packages(db, limit)


@router.get("/packages/{package_id}", response_model=PackageDetailOut)
async def package_detail(package_id: int, db: DB):
    """套餐详情 + 今天以后的出发日期（报告 Q5）。"""
    return await catalog_service.get_package(db, package_id)


@router.get("/packages/{package_id}/reviews", response_model=Page[ReviewOut])
async def package_reviews(package_id: int, db: DB, page: PageNo = 1, size: PageSize = 10):
    return await catalog_service.package_reviews(db, package_id, page, size)
