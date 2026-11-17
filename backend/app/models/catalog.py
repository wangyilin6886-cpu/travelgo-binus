# =====================================================================
# models/catalog.py —— 「产品」相关的 7 张表 + 1 个视图的 ORM 模型
#
#   destinations       城市
#   airlines           航空公司
#   flights            航班
#   hotels             酒店
#   room_types         房型
#   tour_packages      旅游套餐
#   package_schedules  套餐的出发日期
#   v_package_stats    视图：套餐 + 平均分、评价数、售出人数（只读）
#
# 字段和 database/01_schema.sql、03_views.sql 一一对应，写法同 models/user.py：
#   Mapped[类型]         Python 里的类型；带 | None 的列允许 NULL，不带的是 NOT NULL
#   mapped_column(...)   推断不出来的细节：字符串长度、DECIMAL 精度、外键、默认值
#
# 外键 ForeignKey("表.列")：告诉 SQLAlchemy 两张表怎么连接。
#   有了它，写 select(...).join(Airline) 时不用再写 ON 条件，SQLAlchemy 能自己推断；
#   以后写订单模块时要用的 relationship（例如 schedule.package）也靠它。
#   注意：外键约束本身是 01_schema.sql 建的，这里只是「告诉」SQLAlchemy，不会去建。
#
# 金额用 Numeric(12, 2) 对应 DECIMAL(12,2)，在 Python 里是 Decimal（精确小数），不用 float：
#   float 是二进制近似值，0.1 + 0.2 会得到 0.30000000000000004，算钱不能用。
# =====================================================================

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CHAR, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Destination(Base):
    __tablename__ = "destinations"

    destination_id: Mapped[int] = mapped_column(primary_key=True)
    city: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(100))
    airport_code: Mapped[str] = mapped_column(CHAR(3), unique=True)  # 机场三字码，如 CGK
    description: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(500))


class Airline(Base):
    __tablename__ = "airlines"

    airline_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    code: Mapped[str] = mapped_column(CHAR(2), unique=True)  # IATA 二字码，如 GA


class Flight(Base):
    __tablename__ = "flights"

    flight_id: Mapped[int] = mapped_column(primary_key=True)
    airline_id: Mapped[int] = mapped_column(ForeignKey("airlines.airline_id"))
    flight_no: Mapped[str] = mapped_column(String(10))
    # 出发地和目的地都指向 destinations：同一张表被引用两次，查询时要用别名区分（见 services/catalog_service.py）
    origin_id: Mapped[int] = mapped_column(ForeignKey("destinations.destination_id"))
    dest_id: Mapped[int] = mapped_column(ForeignKey("destinations.destination_id"))
    depart_time: Mapped[datetime] = mapped_column(DateTime)
    arrive_time: Mapped[datetime] = mapped_column(DateTime)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    total_seats: Mapped[int]
    # 剩余座位只由触发器修改。后端只读它，下单时不要自己去减
    available_seats: Mapped[int] = mapped_column(default=0)
    is_active: Mapped[bool] = mapped_column(default=True)


class Hotel(Base):
    __tablename__ = "hotels"

    hotel_id: Mapped[int] = mapped_column(primary_key=True)
    destination_id: Mapped[int] = mapped_column(ForeignKey("destinations.destination_id"))
    name: Mapped[str] = mapped_column(String(150))
    address: Mapped[str] = mapped_column(String(255))
    star_rating: Mapped[int]  # TINYINT，1–5
    description: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(default=True)


class RoomType(Base):
    __tablename__ = "room_types"

    room_type_id: Mapped[int] = mapped_column(primary_key=True)
    hotel_id: Mapped[int] = mapped_column(ForeignKey("hotels.hotel_id"))
    name: Mapped[str] = mapped_column(String(50))
    capacity: Mapped[int]  # 每间最多住几人
    price_per_night: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    # 只有总间数，没有「剩余间数」列：剩余数和日期有关，查询时按订单逐晚算（Q2、Q3）
    total_rooms: Mapped[int]


class TourPackage(Base):
    __tablename__ = "tour_packages"

    package_id: Mapped[int] = mapped_column(primary_key=True)
    destination_id: Mapped[int] = mapped_column(ForeignKey("destinations.destination_id"))
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)
    itinerary: Mapped[str | None] = mapped_column(Text)  # 一天一行
    duration_days: Mapped[int]
    base_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    image_url: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(default=True)


class PackageSchedule(Base):
    __tablename__ = "package_schedules"

    schedule_id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("tour_packages.package_id"))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    total_slots: Mapped[int]
    available_slots: Mapped[int] = mapped_column(default=0)  # 和航班座位一样，只由触发器修改


class PackageStats(Base):
    """只读：映射视图 v_package_stats（03_views.sql）。

    视图在 SQLAlchemy 看来和表一样，可以 select、where、order_by，但不能 add / 修改——
    视图本身不存数据，是每次查询时由 tour_packages、reviews、package_bookings 实时算出来的。
    视图没有主键，而 SQLAlchemy 要求每个模型有主键，所以把 package_id 标成主键（它在视图里确实不重复）。
    """
    __tablename__ = "v_package_stats"

    package_id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    destination_id: Mapped[int]
    city: Mapped[str]
    country: Mapped[str]
    duration_days: Mapped[int]
    base_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    image_url: Mapped[str | None]
    is_active: Mapped[bool]
    avg_rating: Mapped[Decimal] = mapped_column(Numeric(3, 1))  # 没有评价时是 0
    review_count: Mapped[int]
    people_sold: Mapped[int]  # 只算 confirmed、completed 订单
    revenue: Mapped[Decimal] = mapped_column(Numeric(12, 2))
