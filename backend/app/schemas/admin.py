# =====================================================================
# schemas/admin.py —— 后台管理接口的请求格式、响应格式
#
# 字段名和前端 frontend/src/api/admin.js 注释里约定的一致。
#
# 后台的「新增」和「修改」用同一个请求模型：前端弹窗表单每次都把全部字段发过来，
# PUT 的意思就是「用这些值整行替换」，所以不用另写一个字段全部可选的修改模型。
#
# 响应能复用前台的就复用（DestinationOut、AirlineOut 在 schemas/catalog.py），
# 只有比前台多出字段的（比如航空公司的航班数）才在这里新写。
# =====================================================================

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, Field, NaiveDatetime, StringConstraints

from app.schemas.booking import BookingDetailOut, split_csv
from app.schemas.catalog import AirlineOut, OrmModel, ScheduleOut
from app.schemas.common import Money


# ---------- 可复用的字段类型 ----------

# 必填的名称：去掉首尾空格后 1 到 N 个字符，N 跟着数据库的 VARCHAR(N) 走
Name50 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]     # 房型名
Name100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]   # 城市、国家、航司
Name150 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]   # 酒店名、套餐名
Name255 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]   # 酒店地址
# 可以不填的介绍：最多 2000 个字符。数据库是 TEXT，能存 65535 字节，这里限制得短一些，
# 前台卡片只显示几行，太长没有意义
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None
# 图片地址：可以不填。上传接口返回的 /static/uploads/xxx.jpg，或外部的 https://… 地址（VARCHAR(500)）
ImageUrl = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None


# 代码类字段：去空格、转大写，再用正则 pattern 限定格式。
# 注意 Pydantic 的处理顺序是：去空格 → 检查 pattern → 转大写。
# pattern 在转大写之前检查，所以正则里要把小写也放进去（a-z），
# 否则用户输入 "cgk" 会直接 422，等不到被转成 "CGK"。
#   ^ 和 $ 表示从头到尾整串都要匹配；[A-Za-z] 是一个字母；{3} 是正好重复 3 次

# 机场三字码：3 个字母，如 CGK
AirportCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")]
# 航空公司 IATA 二字码：2 位，字母或数字。有的航司代码带数字，比如捷星亚洲是 3K
AirlineCode = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{2}$")]
# 航班号：二字码 + 1–4 位数字，如 GA874。\d 是一位数字，{1,4} 是重复 1 到 4 次
FlightNo = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{2}\d{1,4}$")]

# 价格（票价、房价、套餐价都用）：大于 0；max_digits=12、decimal_places=2 对应数据库的 DECIMAL(12,2)，
# 即最多 12 位数字、其中 2 位小数。不限制的话，填一个 13 位的数，MySQL 会报「超出范围」，
# 那个错误编号不在 core/errors.py 的表里，就会变成 500
Price = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class ActiveIn(BaseModel):
    """PATCH …/status 的请求体：停用或启用（航班、酒店、套餐、用户都用它）。"""
    is_active: bool


# ---------- 目的地 ----------

class DestinationIn(BaseModel):
    """POST /api/admin/destinations 和 PUT /api/admin/destinations/{id} 的请求体。
    响应直接用前台的 DestinationOut（字段完全一样）。"""
    city: Name100
    country: Name100
    airport_code: AirportCode
    description: Description = None
    image_url: ImageUrl = None


# ---------- 航空公司 ----------

class AirlineIn(BaseModel):
    """POST /api/admin/airlines 和 PUT /api/admin/airlines/{id} 的请求体。"""
    name: Name100
    code: AirlineCode


class AdminAirlineOut(AirlineOut):
    """后台航空公司列表的每一项：在前台的 AirlineOut（airline_id、name、code）基础上多一个航班数。
    继承 AirlineOut，就只用写多出来的字段。"""
    flight_count: int  # 这家航司一共有多少班航班（包括已经飞过的、停用的）；不是 0 就删不掉


# ---------- 航班 ----------

class FlightIn(BaseModel):
    """POST /api/admin/flights 和 PUT /api/admin/flights/{id} 的请求体。

    这里只检查每个字段自己的格式。牵涉两个字段的规则——出发地和目的地不同、到达晚于起飞——
    不在这里写：数据库已经有 CHECK 约束 chk_flights_route、chk_flights_time，
    违反时 MySQL 报 3819，core/errors.py 按约束名换成 CHECK_MESSAGES 里的英文提示，返回 400。
    同一条规则只在一个地方写，以后要改也只改一处。
    剩余座位不在请求里：它只由触发器维护（新建时等于总座位，改总座位时跟着加减）。
    """
    airline_id: int
    flight_no: FlightNo
    origin_id: int
    dest_id: int
    # NaiveDatetime：不带时区的时间，如 "2026-11-05T08:00:00"。
    # 系统里所有时间都按雅加达时间（WIB）存、不带时区（开发文档第 8 节的约定）；
    # 有人传 "2026-11-05T08:00:00Z" 这种带时区的，直接 422，免得存进去的时间差了几个小时
    depart_time: NaiveDatetime
    arrive_time: NaiveDatetime
    price: Price
    # 1–900 座：和前端输入框的范围一致（最大的客机 A380 约 850 座）
    total_seats: int = Field(ge=1, le=900)


class AdminFlightOut(OrmModel):
    """后台航班列表的每一项，新增、修改后也返回这个格式。
    OrmModel（schemas/catalog.py）是打开了 from_attributes 的 BaseModel，能直接读查询结果的行。"""
    flight_id: int
    airline_id: int        # 编号给弹窗表单回填下拉框用
    airline_code: str      # 二字码给表格显示用
    flight_no: str
    origin_id: int
    dest_id: int
    origin: str            # 出发机场代码，如 CGK
    destination: str       # 到达机场代码，如 NRT
    depart_time: datetime
    arrive_time: datetime
    price: Money
    total_seats: int
    available_seats: int
    seats_sold: int        # 已售 = 总座位 - 剩余座位，查询时算出来，表里没有这一列
    is_active: bool


# ---------- 酒店、房型 ----------

class HotelIn(BaseModel):
    """POST /api/admin/hotels 和 PUT /api/admin/hotels/{id} 的请求体。"""
    destination_id: int  # 城市编号不存在时，数据库外键拒绝 → 400
    name: Name150
    address: Name255
    star_rating: int = Field(ge=1, le=5)
    description: Description = None
    image_url: ImageUrl = None


class AdminHotelItem(OrmModel):
    """后台酒店列表的每一项。"""
    hotel_id: int
    name: str
    destination_id: int
    city: str
    star_rating: int
    room_type_count: int  # 有几种房型；0 表示还没加房型，前台搜不到它
    is_active: bool


class RoomTypeIn(BaseModel):
    """新增房型 POST /api/admin/hotels/{id}/room-types、修改房型 PUT /api/admin/room-types/{id} 的请求体。
    范围和前端输入框一致：每间 1–10 人，1–500 间。"""
    name: Name50
    capacity: int = Field(ge=1, le=10)
    price_per_night: Price
    total_rooms: int = Field(ge=1, le=500)


class RoomTypeOut(OrmModel):
    room_type_id: int
    name: str
    capacity: int
    price_per_night: Money
    total_rooms: int


class AdminHotelDetail(OrmModel):
    """酒店详情（编辑页用）：酒店本身的字段 + 全部房型。新增、修改酒店后也返回这个格式。"""
    hotel_id: int
    destination_id: int
    name: str
    address: str
    star_rating: int
    description: str | None
    image_url: str | None
    is_active: bool
    room_types: list[RoomTypeOut]


# ---------- 套餐、出发日期 ----------

class PackageIn(BaseModel):
    """POST /api/admin/packages 和 PUT /api/admin/packages/{id} 的请求体。"""
    destination_id: int
    title: Name150
    description: Description = None
    # 行程：一天一行，详情页按行显示。比介绍长，放宽到 5000 个字符
    itinerary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)] | None = None
    duration_days: int = Field(ge=1, le=30)
    base_price: Price
    image_url: ImageUrl = None


class AdminPackageItem(OrmModel):
    """后台套餐列表的每一项。"""
    package_id: int
    title: str
    destination_id: int
    city: str
    duration_days: int
    base_price: Money
    image_url: str | None
    schedule_count: int  # 一共几期出发日期（包括已经出发的）
    is_active: bool


class AdminPackageDetail(OrmModel):
    """套餐详情（编辑页用）：套餐本身的字段 + 全部出发日期（包括已经出发的，前台只显示以后的）。"""
    package_id: int
    destination_id: int
    title: str
    description: str | None
    itinerary: str | None
    duration_days: int
    base_price: Money
    image_url: str | None
    is_active: bool
    schedules: list[ScheduleOut]  # 和前台套餐详情里的出发日期格式一样，直接复用


class ScheduleIn(BaseModel):
    """新增出发日期 POST /api/admin/packages/{id}/schedules、修改 PUT /api/admin/schedules/{id} 的请求体。
    结束日期必须等于「出发日期 + 套餐天数 - 1」，这条要查套餐的天数，在 service 里检查。"""
    start_date: date
    end_date: date
    total_slots: int = Field(ge=1, le=500)


# ---------- 图片上传 ----------

class UploadOut(BaseModel):
    """POST /api/admin/uploads 的返回：图片的访问地址，前端把它填进表单的 image_url。"""
    url: str


# ---------- 订单管理 ----------

class AdminBookingItem(OrmModel):
    """后台订单列表的每一项。"""
    booking_id: int
    booking_code: str
    customer_name: str
    customer_email: str
    created_at: datetime
    status: str
    total_amount: Money
    # 查询里用 GROUP_CONCAT 拼成 "flight,hotel"，先拆成列表（split_csv 和「我的订单」共用）
    item_types: Annotated[list[str], BeforeValidator(split_csv)]


class CustomerOut(OrmModel):
    """订单详情里的客户信息：只给联系方式，不给密码哈希等其他字段。"""
    user_id: int
    full_name: str
    email: str
    phone: str | None


class AdminBookingDetail(BookingDetailOut):
    """后台订单详情 = 客户看到的订单详情（继承 BookingDetailOut 的全部字段）+ 客户信息。"""
    customer: CustomerOut


class BookingStatusIn(BaseModel):
    """PATCH /api/admin/bookings/{id}/status 的请求体。
    只能改成这两种：付款以外的方式确认收款（pending → confirmed），行程结束（confirmed → completed）。
    取消不走这里，走和客户共用的取消接口（存储过程要归还座位、检查规则）。
    从哪个状态能改到哪个状态，由触发器 trg_bookings_before_update 把关，不允许的变化报 1644 → 409。"""
    status: Literal["confirmed", "completed"]


# ---------- 用户管理 ----------

class AdminUserItem(OrmModel):
    """后台用户列表的每一项。没有 password_hash：响应模型里不列，就绝不会出现在 JSON 里。"""
    user_id: int
    full_name: str
    email: str
    phone: str | None
    role: str
    is_active: bool
    created_at: datetime
    booking_count: int  # 下过的订单数（各种状态都算）


class AdminUserBooking(OrmModel):
    """用户详情里的一条订单历史。"""
    booking_id: int
    booking_code: str
    created_at: datetime
    status: str
    total_amount: Money


class AdminUserDetail(OrmModel):
    """用户详情 + 这个用户的全部订单（新的在前）。"""
    user_id: int
    full_name: str
    email: str
    phone: str | None
    role: str
    is_active: bool
    created_at: datetime
    bookings: list[AdminUserBooking]


# ---------- 评价管理 ----------

class AdminReviewItem(OrmModel):
    """后台评价列表的每一项：评价本身 + 套餐名 + 客户姓名。"""
    review_id: int
    package_id: int
    package_title: str
    user_id: int
    full_name: str
    rating: int
    comment: str | None
    created_at: datetime
