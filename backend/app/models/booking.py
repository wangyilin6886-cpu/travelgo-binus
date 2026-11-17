# =====================================================================
# models/booking.py —— 订单相关的 6 张表
#
#   bookings                                       订单主表
#   flight_bookings / hotel_bookings / package_bookings   三种明细
#   travelers                                      旅客（按护照号复用）
#   booking_travelers                              订单和旅客的关联表（多对多）
#   payments                                       付款记录
#
# 字段和 database/01_schema.sql 一一对应。
# 和前面几个模型文件不同的是，这里用到了 relationship（关系）：
#   booking.flights.append(FlightBooking(...))
# 往订单的「机票明细」列表里加一项，commit 时 SQLAlchemy 会自动按正确的顺序插入：
# 先插 bookings 拿到 booking_id，再把它填进明细的 booking_id 列，再插明细。
# 下单时不用手动记「刚插入的订单编号」（Q6 里 SQL 写法要用 LAST_INSERT_ID()）。
#
# 关系只在下单时用来「往里加」。读订单详情时，这些关系一个都不读：
# 异步会话不能懒加载（读一个没加载过的关系会报 MissingGreenlet），
# 所以详情是用 select() 明确 JOIN 查出来的，见 services/booking_service.py。
# =====================================================================

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, Numeric, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

# ---------- 关联表 booking_travelers ----------
# 这张表只有两列外键、没有别的数据，所以不写成类，用 Table 描述就够了。
# 下面 Booking.travelers 的 secondary=booking_travelers 告诉 SQLAlchemy：订单和旅客通过这张表连接。
# 往 booking.travelers 里 append 一位旅客，commit 时就自动往这张表插一行 (booking_id, traveler_id)
booking_travelers = Table(
    "booking_travelers",
    Base.metadata,
    Column("booking_id", ForeignKey("bookings.booking_id"), primary_key=True),
    Column("traveler_id", ForeignKey("travelers.traveler_id"), primary_key=True),
)


class Booking(Base):
    __tablename__ = "bookings"

    booking_id: Mapped[int] = mapped_column(primary_key=True)
    booking_code: Mapped[str] = mapped_column(String(20), unique=True)  # 给客户看的订单号，如 BK20261017A3F9C2
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    # 状态只能按 pending → confirmed → completed、pending/confirmed → cancelled 变化，由触发器检查。
    # 付款成功后由触发器改成 confirmed，所以付款后要 refresh 才能读到新状态
    status: Mapped[str] = mapped_column(
        Enum("pending", "confirmed", "completed", "cancelled"), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # 一对多：一个订单有多行明细。back_populates 指向明细类里对应的那个属性，两边互相知道对方
    flights: Mapped[list["FlightBooking"]] = relationship(back_populates="booking")
    hotels: Mapped[list["HotelBooking"]] = relationship(back_populates="booking")
    packages: Mapped[list["PackageBooking"]] = relationship(back_populates="booking")
    # 多对多：经过关联表 booking_travelers
    travelers: Mapped[list["Traveler"]] = relationship(secondary=booking_travelers)


class FlightBooking(Base):
    """订单里的一张机票（一个航班，num_passengers 位乘客）。"""
    __tablename__ = "flight_bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.booking_id"))
    flight_id: Mapped[int] = mapped_column(ForeignKey("flights.flight_id"))
    num_passengers: Mapped[int]
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # 下单时的票价 × 人数，之后改价也不变

    booking: Mapped["Booking"] = relationship(back_populates="flights")


class HotelBooking(Base):
    """订单里的一项住宿（一种房型，num_rooms 间，从 check_in 住到 check_out）。"""
    __tablename__ = "hotel_bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.booking_id"))
    room_type_id: Mapped[int] = mapped_column(ForeignKey("room_types.room_type_id"))
    check_in: Mapped[date] = mapped_column(Date)
    check_out: Mapped[date] = mapped_column(Date)
    num_rooms: Mapped[int]
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # 每晚价格 × 晚数 × 间数

    booking: Mapped["Booking"] = relationship(back_populates="hotels")


class PackageBooking(Base):
    """订单里的一个套餐（某一期出发日期，num_people 人）。"""
    __tablename__ = "package_bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.booking_id"))
    schedule_id: Mapped[int] = mapped_column(ForeignKey("package_schedules.schedule_id"))
    num_people: Mapped[int]
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # 每人价格 × 人数

    booking: Mapped["Booking"] = relationship(back_populates="packages")


class Traveler(Base):
    """实际出行的人。同一个护照号只有一行，多个订单共用（多对多）。"""
    __tablename__ = "travelers"

    traveler_id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    passport_no: Mapped[str] = mapped_column(String(20), unique=True)
    date_of_birth: Mapped[date] = mapped_column(Date)


class Payment(Base):
    """一次付款尝试。一个订单可以有多条（先失败再成功），成功的只能有一条（触发器保证）。"""
    __tablename__ = "payments"

    payment_id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.booking_id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # 必须等于订单总额（触发器检查）
    method: Mapped[str] = mapped_column(Enum("card", "ewallet", "transfer"))
    status: Mapped[str] = mapped_column(Enum("pending", "success", "failed"))
    paid_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
