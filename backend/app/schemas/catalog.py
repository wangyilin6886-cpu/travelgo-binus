# =====================================================================
# schemas/catalog.py —— 前台查询接口的响应格式
#
# 前台查询都是 GET，参数在地址里（?origin_id=1&date=...），由路由函数的参数直接接收，
# 所以这里只有响应模型（…Out），没有请求模型。
# 字段名和前端 frontend/src/api/catalog.js 注释里约定的一致。
#
# 所有模型都开 from_attributes=True：允许从 ORM 对象（destination.city）或
# 查询结果的行（row.city）上按属性名取值，路由里直接 return 查询结果就行。
# =====================================================================

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.common import Money, Rating


class OrmModel(BaseModel):
    """本文件所有响应模型的父类：统一打开 from_attributes，不用每个类都写一遍。"""
    model_config = ConfigDict(from_attributes=True)


# ---------- 目的地、航空公司 ----------

class DestinationOut(OrmModel):
    """GET /api/destinations 的每一项（下拉框、首页用）。"""
    destination_id: int
    city: str
    country: str
    airport_code: str
    description: str | None
    image_url: str | None


class PopularDestinationOut(OrmModel):
    """GET /api/destinations/popular 的每一项（报告 Q14）。"""
    destination_id: int
    city: str
    country: str
    description: str | None
    image_url: str | None
    bookings: int  # 去过这个城市的有效订单数（confirmed + completed）


class AirlineOut(OrmModel):
    airline_id: int
    name: str
    code: str


# ---------- 航班 ----------

class FlightOut(OrmModel):
    """航班搜索结果的每一项，也是航班详情（报告 Q1）。"""
    flight_id: int
    airline: str          # 航空公司全称，如 Garuda Indonesia
    airline_code: str     # 二字码，如 GA
    flight_no: str
    origin: str           # 出发机场代码，如 CGK
    destination: str      # 到达机场代码，如 NRT
    depart_time: datetime  # 输出成 "2026-11-05T08:00:00"（WIB，不带时区）
    arrive_time: datetime
    price: Money          # 每人票价
    available_seats: int


class FlightCalendarDay(OrmModel):
    """机票结果页顶部「低价日历」的一天（报告 Q20）。一次返回连续 7 天，没有航班的日子也有一项。"""
    day: date
    min_price: Money | None  # 这天能订的航班里最低的每人票价；这天没有能订的航班时是 None，前端显示「—」
    flights: int             # 这天能订的航班有几班


class FlightDealOut(OrmModel):
    """首页「特价机票」的一项：从出发城市飞到某个目的地最便宜的那一班（报告 Q21）。"""
    flight_id: int
    destination_id: int   # 目的地编号，前端拼搜索地址用
    city: str
    country: str
    airport_code: str
    image_url: str | None
    price: Money          # 这一班的每人票价，也就是飞这个目的地的最低价
    depart_time: datetime


# ---------- 酒店 ----------

class HotelSearchOut(OrmModel):
    """酒店搜索结果的每一项（报告 Q2）：只有能住下、又有空房的酒店才会出现。"""
    hotel_id: int
    name: str
    address: str
    star_rating: int
    image_url: str | None
    price_from: Money  # 符合条件的房型里最低的每晚价格
    rooms_left: int    # 符合条件的房型在这几晚剩余间数之和


class HotelOut(OrmModel):
    """酒店详情。"""
    hotel_id: int
    destination_id: int
    city: str
    country: str
    name: str
    address: str
    star_rating: int
    description: str | None
    image_url: str | None


class RoomAvailabilityOut(OrmModel):
    """酒店详情页里每种房型在所选日期的剩余间数（报告 Q3）。"""
    room_type_id: int
    name: str
    capacity: int
    price_per_night: Money
    total_rooms: int
    rooms_left: int  # 这几晚里最忙的那一晚还剩几间；0 表示订满，前端把这一行灰掉


# ---------- 套餐 ----------

class PackageCard(OrmModel):
    """套餐列表、首页推荐里的一张卡片（报告 Q4）。"""
    package_id: int
    title: str
    description: str | None
    city: str
    country: str
    duration_days: int
    base_price: Money
    image_url: str | None
    avg_rating: Rating  # 没有评价时是 0，前端看 review_count = 0 显示「暂无评价」
    review_count: int
    people_sold: int


class ScheduleOut(OrmModel):
    """套餐的一期出发日期（报告 Q5）。"""
    schedule_id: int
    start_date: date
    end_date: date
    total_slots: int
    available_slots: int


class RatingCount(OrmModel):
    """评分分布的一项：打了几星的评价有几条。"""
    rating: int  # 星级 1–5
    count: int   # 打这个星级的评价条数，没人打时是 0


class PackageDetailOut(OrmModel):
    """套餐详情：基本信息 + 评分 + 今天以后的各期出发日期。"""
    package_id: int
    title: str
    description: str | None
    itinerary: str | None
    duration_days: int
    base_price: Money
    image_url: str | None
    destination_id: int
    city: str
    country: str
    avg_rating: Rating
    review_count: int
    people_sold: int                  # 售出人数（视图 v_package_stats），详情页显示「N travelers booked」
    rating_counts: list[RatingCount]  # 评分分布，固定 5 项，从 5 星排到 1 星，详情页评价区的分布条用
    schedules: list[ScheduleOut]      # 嵌套：每一项按 ScheduleOut 的格式输出


class ReviewOut(OrmModel):
    """套餐评价列表的每一项。只给出评价人的姓名，不给邮箱等其他信息。"""
    review_id: int
    full_name: str
    rating: int
    comment: str | None
    created_at: datetime
