# =====================================================================
# schemas/booking.py —— 订单和评价接口的请求格式、响应格式
#
# 字段名和前端 frontend/src/api/bookings.js 注释里约定的一致（开发文档第 8 节的示例也是这些字段）。
# 请求模型负责挡住格式不对的输入（422）；业务规则（住得下吗、护照号冲突吗）在 services 里检查（400 / 409）；
# 库存和状态规则在触发器里（409）。三层各管一段。
# =====================================================================

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, PastDate, StringConstraints

from app.schemas.common import Money


class OrmModel(BaseModel):
    """响应模型的父类：允许从 ORM 对象或查询结果的行上按属性名取值。"""
    model_config = ConfigDict(from_attributes=True)


# =====================================================================
# 下单的请求体
# =====================================================================

class TravelerIn(BaseModel):
    """一位旅客。"""
    # 去掉首尾空格，2–100 个字符
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    # 护照号：去掉空格并转成大写，"b1234567 " 和 "B1234567" 算同一个护照号（to_upper 就是转大写）
    passport_no: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=5, max_length=20)]
    # PastDate：必须是今天以前的日期，填了未来的生日直接 422
    date_of_birth: PastDate


class FlightItemIn(BaseModel):
    """购物车里的一张机票：只传航班编号。价格和人数后端自己定，前端传了也不用。"""
    flight_id: int


class HotelItemIn(BaseModel):
    """一项住宿：房型、日期、间数。晚数和价格后端算。"""
    room_type_id: int
    check_in: date
    check_out: date
    num_rooms: int = Field(ge=1, le=10)


class PackageItemIn(BaseModel):
    """一个套餐：只传哪一期（出发日期编号）。"""
    schedule_id: int


class BookingCreate(BaseModel):
    """POST /api/bookings 的请求体。三种明细都可以是空列表，但不能全空（service 里检查）。"""
    flights: list[FlightItemIn] = []
    hotels: list[HotelItemIn] = []
    packages: list[PackageItemIn] = []
    # 至少 1 位、最多 9 位旅客。机票的乘客数、套餐的人数都等于这里的人数
    travelers: list[TravelerIn] = Field(min_length=1, max_length=9)


class PaymentCreate(BaseModel):
    """POST /api/bookings/{id}/payments 的请求体。"""
    method: Literal["card", "ewallet", "transfer"]
    # 演示用的「模拟付款结果」：没有真的支付网关，前端选「模拟失败」就传 failed
    result: Literal["success", "failed"] = "success"


# =====================================================================
# 下单、付款的返回：订单的基本信息
# =====================================================================

class BookingOut(OrmModel):
    booking_id: int
    booking_code: str
    status: str  # 下单后是 pending；付款成功后是 confirmed
    total_amount: Money
    created_at: datetime


# =====================================================================
# 我的订单（报告 Q9）
# =====================================================================

def split_csv(value):
    """Q9 用 GROUP_CONCAT 把类型拼成一个字符串 "flight,hotel"，这里拆成列表 ["flight", "hotel"]。"""
    if isinstance(value, str):
        return value.split(",") if value else []
    return value


class MyBookingItem(OrmModel):
    booking_id: int
    booking_code: str
    created_at: datetime
    status: str
    total_amount: Money
    # BeforeValidator：Pydantic 校验类型之前，先用 split_csv 把字符串变成列表
    item_types: Annotated[list[str], BeforeValidator(split_csv)]
    trip_start: date  # 所有明细里最早的开始日期
    trip_end: date    # 最晚的结束日期
    travelers: int    # 旅客人数


# =====================================================================
# 订单详情
# =====================================================================

class FlightLine(OrmModel):
    flight_id: int
    flight_no: str
    airline: str
    origin: str
    destination: str
    depart_time: datetime
    arrive_time: datetime
    num_passengers: int
    subtotal: Money


class HotelLine(OrmModel):
    hotel_id: int
    hotel_name: str
    room_type: str
    check_in: date
    check_out: date
    num_rooms: int
    subtotal: Money


class PackageLine(OrmModel):
    schedule_id: int
    package_id: int
    title: str
    start_date: date
    end_date: date
    num_people: int
    subtotal: Money
    can_review: bool  # 订单已完成、而且下单的客户还没评过这个套餐


class TravelerOut(OrmModel):
    full_name: str
    passport_no: str
    date_of_birth: date


class PaymentOut(OrmModel):
    payment_id: int
    method: str
    status: str  # success / failed
    amount: Money
    paid_at: datetime


class BookingDetailOut(BookingOut):
    """订单详情 = 基本信息（继承 BookingOut 的 5 个字段）+ 明细、旅客、付款记录 + 能否取消。"""
    can_cancel: bool  # 后端算好，前端只管显示或隐藏「取消」按钮
    flights: list[FlightLine]
    hotels: list[HotelLine]
    packages: list[PackageLine]
    travelers: list[TravelerOut]
    payments: list[PaymentOut]


# =====================================================================
# 评价
# =====================================================================

class ReviewCreate(BaseModel):
    """POST /api/reviews 的请求体。"""
    package_id: int
    rating: int = Field(ge=1, le=5)  # 1–5 星；数据库还有 CHECK 约束兜底
    # 可以只打分不写字（None）；写了最多 1000 个字
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None


class ReviewCreated(BaseModel):
    review_id: int
