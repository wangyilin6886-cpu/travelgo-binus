# =====================================================================
# schemas/report.py —— Dashboard 和报表接口的响应格式
#
# 字段名和前端 frontend/src/api/admin.js 注释里约定的一致；
# 每个格式对应 database/report_queries.sql 里的一条查询（注释里标了 Q 几）。
# 报表接口的参数都在地址里，所以这里只有响应模型。
# =====================================================================

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

from app.schemas.catalog import OrmModel
from app.schemas.common import Money, Rating

# 百分比（满座率、入住率）：SQL 里 ROUND(..., 1) 算出来是 Decimal，JSON 里输出成数字，同 Money
Percent = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


# ---------- Dashboard ----------

class DashboardCards(OrmModel):
    """顶部 4 个统计卡片（Q17）。"""
    bookings_today: int
    revenue_this_month: Money  # 本月下单、已确认或已完成的订单总额
    customers: int
    pending_bookings: int      # 待付款订单数


class MonthlyRevenueRow(OrmModel):
    """某个月三种产品的收入（Q12）。Dashboard 的折线图和报表页的柱状图都用它。"""
    month: str  # "2026-07"
    flights: Money
    hotels: Money
    packages: Money
    total: Money


class RevenueMix(BaseModel):
    """收入构成饼图：近 12 个月三种产品各自的收入合计。"""
    flights: Money
    hotels: Money
    packages: Money


class LatestBooking(OrmModel):
    booking_id: int
    booking_code: str
    customer_name: str
    status: str
    total_amount: Money
    created_at: datetime


class LowStockItem(OrmModel):
    """低库存提醒的一项（Q18）。"""
    kind: str       # 'flight' 或 'package'
    ref_id: int     # 航班编号或套餐编号，前端点击后跳到对应的管理页
    item: str       # 显示的名称：航班是 "GA874 2026-12-18"，套餐是 "套餐名 2026-12-20"
    left_count: int # 剩余座位或名额


class DashboardOut(BaseModel):
    """GET /api/admin/dashboard：Dashboard 页面要的全部数据，一次返回。"""
    cards: DashboardCards
    monthly_revenue: list[MonthlyRevenueRow]
    revenue_mix: RevenueMix
    latest_bookings: list[LatestBooking]
    low_stock: list[LowStockItem]


# ---------- 报表 ----------

class TopPackageRow(OrmModel):
    """畅销套餐（Q13）。"""
    package_id: int
    title: str
    city: str
    people_sold: int
    revenue: Money
    avg_rating: Rating


class TopDestinationRow(OrmModel):
    """热门目的地（Q14）。"""
    destination_id: int
    city: str
    country: str
    bookings: int


class FlightLoadRow(OrmModel):
    """航班满座率（Q15）。"""
    flight_id: int
    flight_no: str
    origin: str
    destination: str
    depart_time: datetime
    total_seats: int
    seats_sold: int
    load_factor_pct: Percent  # 已售 ÷ 总座位 × 100，一位小数


class HotelOccupancyRow(OrmModel):
    """酒店月入住率（Q16）。"""
    hotel_id: int
    name: str
    room_nights_available: int  # 本月可卖的间夜数 = 总间数 × 本月天数
    room_nights_sold: int       # 本月卖出的间夜数（一间房住一晚算 1）
    occupancy_pct: Percent


class TopCustomerRow(OrmModel):
    """客户消费排行（Q19）。"""
    user_id: int
    full_name: str
    bookings: int
    spent: Money
    spend_rank: int  # RANK() 算出的名次：消费相同名次相同，下一名跳号（1、1、3）
