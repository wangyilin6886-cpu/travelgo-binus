# =====================================================================
# services/admin_catalog_service.py —— 后台「产品资料」管理：
#   目的地、航空公司、航班、酒店 + 房型、套餐 + 出发日期
#   通用小工具 get_or_404、apply_changes、count_text 在 services/crud.py
#
# 前台只读这些表（services/catalog_service.py），后台负责增删改。
#
# 增删改的套路每张表都一样：
#   新增：检查 → db.add(新对象) → commit → 返回对象
#         commit 时 SQLAlchemy 执行 INSERT，MySQL 分配的自增编号会自动写回对象上，
#         所以返回的对象里已经有 destination_id 了
#   修改：按编号取出对象（没有就 404）→ 检查 → 把新值逐个赋给对象 → commit → 返回对象
#         给对象的属性赋值后，SQLAlchemy 记下哪些字段变了，commit 时自动生成 UPDATE
#   删除：按编号取出对象 → 检查还有没有别的数据在用 → db.delete(对象) → commit
#
# 「检查」是为了给管理员一句看得懂的话（哪个代码被谁占用、被多少航班用着）。
# 即使检查漏了——比如两个管理员同时操作，检查时还没冲突、写入时才冲突——
# 数据库的唯一约束（1062）和外键（1217）还会再拦一次，core/errors.py 把它们变成 409，
# 数据不会出错，只是提示没那么具体。
# =====================================================================

from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy import Row, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import paginate
from app.models import (Airline, Booking, Destination, Flight, FlightBooking, Hotel, HotelBooking, PackageBooking,
                        PackageSchedule, RoomType, TourPackage)
from app.schemas.admin import AirlineIn, DestinationIn, FlightIn, HotelIn, PackageIn, RoomTypeIn, ScheduleIn
from app.services.catalog_service import Dest, Origin
from app.services.crud import apply_changes, count_text, get_or_404


# =====================================================================
# 目的地
# =====================================================================

async def list_destinations(db: AsyncSession) -> list[Destination]:
    """后台列表：按编号排，新加的在最后，方便管理员找到刚加的那条（前台下拉框是按城市名排）。"""
    return (await db.scalars(select(Destination).order_by(Destination.destination_id))).all()


async def check_airport_code(db: AsyncSession, code: str, exclude_id: int | None = None) -> None:
    """机场代码不能和别的城市重复，重复就 409，并说出被哪个城市占用了。

    exclude_id：修改时传入正在改的那个城市的编号，把它自己排除掉——
    否则只改了城市介绍、代码没变，也会查到「CGK 已被占用」（被它自己占着）。
    """
    stmt = select(Destination.city).where(Destination.airport_code == code)
    if exclude_id is not None:
        stmt = stmt.where(Destination.destination_id != exclude_id)  # 再加一个 WHERE 条件，两个条件是 AND
    city = await db.scalar(stmt)  # 取第一行第一列，查不到是 None
    if city is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Airport code {code} is already used by {city}")


async def create_destination(db: AsyncSession, data: DestinationIn) -> Destination:
    await check_airport_code(db, data.airport_code)
    # **data.model_dump()：把 dict 展开成关键字参数，等于 Destination(city=..., country=..., ...)
    destination = Destination(**data.model_dump())
    db.add(destination)
    await db.commit()
    return destination


async def update_destination(db: AsyncSession, destination_id: int, data: DestinationIn) -> Destination:
    destination = await get_or_404(db, Destination, destination_id, "Destination")
    await check_airport_code(db, data.airport_code, exclude_id=destination_id)
    apply_changes(destination, data)
    await db.commit()
    return destination


async def delete_destination(db: AsyncSession, destination_id: int) -> None:
    """有航班（出发或到达）、酒店、套餐在用的城市不能删，409 并列出被什么用着。

    为什么不允许删、也不提供「停用」：目的地被历史订单间接引用着（订单 → 航班 → 城市），
    删掉的话历史订单就查不出去了哪里。目的地也没有 is_active 列，加城市、改名字就够用了。
    """
    destination = await get_or_404(db, Destination, destination_id, "Destination")

    # SELECT COUNT(*) FROM flights WHERE origin_id = ? OR dest_id = ?
    # or_(a, b)：SQL 的 OR；航班的出发地或目的地是这个城市，都算在用
    flights = await db.scalar(
        select(func.count()).select_from(Flight)
        .where(or_(Flight.origin_id == destination_id, Flight.dest_id == destination_id))
    )
    hotels = await db.scalar(select(func.count()).select_from(Hotel).where(Hotel.destination_id == destination_id))
    packages = await db.scalar(
        select(func.count()).select_from(TourPackage).where(TourPackage.destination_id == destination_id)
    )

    # 只列出数量不是 0 的，比如 ["6 flights", "2 hotels"]
    used = [count_text(n, word) for n, word in ((flights, "flight"), (hotels, "hotel"), (packages, "package")) if n]
    if used:
        # ", ".join(列表)：用逗号把列表连成一句，如 "6 flights, 2 hotels"
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete {destination.city}: it is used by {', '.join(used)}")

    await db.delete(destination)  # 标记删除；commit 时才真正执行 DELETE
    await db.commit()


# =====================================================================
# 航空公司
# =====================================================================

async def list_airlines(db: AsyncSession) -> list:
    """全部航空公司 + 每家的航班数，按二字码排。

    SELECT a.airline_id, a.name, a.code, COUNT(f.flight_id) AS flight_count
      FROM airlines a LEFT JOIN flights f ON f.airline_id = a.airline_id
     GROUP BY a.airline_id
     ORDER BY a.code

    用 LEFT JOIN（outerjoin）而不是 JOIN：一班航班都没有的新航司也要出现在列表里，
    它连不到任何航班，f 的列全是 NULL。COUNT(f.flight_id) 只数非 NULL 的值，所以得到 0；
    如果写 COUNT(*)，这一行本身会被数进去，得到错误的 1。
    """
    stmt = (
        select(Airline.airline_id, Airline.name, Airline.code,
               func.count(Flight.flight_id).label("flight_count"))  # label 就是 SQL 的 AS 起别名
        .outerjoin(Flight, Flight.airline_id == Airline.airline_id)
        .group_by(Airline.airline_id)
        .order_by(Airline.code)
    )
    # 选的是几个列而不是整个模型，所以用 execute(...).all()，每一行可以按 row.name 取值
    return (await db.execute(stmt)).all()


async def check_airline_code(db: AsyncSession, code: str, exclude_id: int | None = None) -> None:
    """二字码不能重复，写法和 check_airport_code 一样。"""
    stmt = select(Airline.name).where(Airline.code == code)
    if exclude_id is not None:
        stmt = stmt.where(Airline.airline_id != exclude_id)
    name = await db.scalar(stmt)
    if name is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Airline code {code} is already used by {name}")


async def create_airline(db: AsyncSession, data: AirlineIn) -> Airline:
    await check_airline_code(db, data.code)
    airline = Airline(**data.model_dump())
    db.add(airline)
    await db.commit()
    return airline


async def update_airline(db: AsyncSession, airline_id: int, data: AirlineIn) -> Airline:
    airline = await get_or_404(db, Airline, airline_id, "Airline")
    await check_airline_code(db, data.code, exclude_id=airline_id)
    apply_changes(airline, data)
    await db.commit()
    return airline


async def delete_airline(db: AsyncSession, airline_id: int) -> None:
    """还有航班的航空公司不能删（理由同目的地：历史订单要能查到是哪家航司）。"""
    airline = await get_or_404(db, Airline, airline_id, "Airline")
    flights = await db.scalar(select(func.count()).select_from(Flight).where(Flight.airline_id == airline_id))
    if flights:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete {airline.name}: it is used by {count_text(flights, 'flight')}")
    await db.delete(airline)
    await db.commit()


# =====================================================================
# 航班
#
# 剩余座位 available_seats 后端从来不写，全由触发器维护：
#   新增航班：trg_flights_before_insert 把剩余座位设成总座位
#   修改总座位：trg_flights_before_update 让剩余座位加上变化量（已售不变）；
#     改得比已售还少时剩余会变成负数，CHECK 约束 chk_flights_seats 拒绝 → 400
# 所以新增、修改之后，要重新查一次才能拿到触发器算出来的剩余座位（见 get_admin_flight）。
# =====================================================================

def admin_flight_query():
    """后台航班列表、以及新增 / 修改后返回的那一行，共用这个查询。

    和前台的 flight_query()（services/catalog_service.py）一样是四表 JOIN，
    多取了几列后台要的：各种编号（弹窗表单回填下拉框用）、总座位、是否启用，以及算出来的已售座位。
    出发地、目的地的两个别名 Origin、Dest 直接从 catalog_service 导入，不重复定义。
    """
    return (
        select(
            Flight.flight_id,
            Flight.airline_id,
            Airline.code.label("airline_code"),
            Flight.flight_no,
            Flight.origin_id,
            Flight.dest_id,
            Origin.airport_code.label("origin"),
            Dest.airport_code.label("destination"),
            Flight.depart_time,
            Flight.arrive_time,
            Flight.price,
            Flight.total_seats,
            Flight.available_seats,
            # 两列相减可以直接写在 select 里，生成 SQL 的 (total_seats - available_seats) AS seats_sold
            (Flight.total_seats - Flight.available_seats).label("seats_sold"),
            Flight.is_active,
        )
        .join(Airline, Airline.airline_id == Flight.airline_id)
        .join(Origin, Origin.destination_id == Flight.origin_id)
        .join(Dest, Dest.destination_id == Flight.dest_id)
    )


async def list_flights(db: AsyncSession, flight_no: str | None, airline_id: int | None,
                       day: date | None, page: int, size: int) -> dict:
    """后台航班列表：三个筛选条件都可选（不传就不筛），按起飞时间排，分页。
    包括已经飞过的和停用的航班——后台要能看到全部。"""
    stmt = admin_flight_query()
    if flight_no:
        # .contains(x) 生成 LIKE '%x%'：模糊匹配，输入 GA8 能找到 GA874、GA875。
        # MySQL 默认的比较不分大小写，输入 ga8 也一样能找到。
        # autoescape=True：把用户输入里的 % 和 _ 当普通字符，不当 LIKE 的通配符，否则输入一个 % 会匹配全部
        stmt = stmt.where(Flight.flight_no.contains(flight_no.strip(), autoescape=True))
    if airline_id:
        stmt = stmt.where(Flight.airline_id == airline_id)
    if day:
        # 和前台机票搜索一样：写成「>= 当天 00:00 且 < 第二天 00:00」，不在列外面套 DATE()，索引才用得上
        day_start = datetime.combine(day, time.min)
        stmt = stmt.where(Flight.depart_time >= day_start, Flight.depart_time < day_start + timedelta(days=1))
    # 起飞时间相同时再按编号排，保证翻页时顺序稳定，不会同一班出现在两页里
    stmt = stmt.order_by(Flight.depart_time, Flight.flight_id)
    return await paginate(db, stmt, page, size)


async def get_admin_flight(db: AsyncSession, flight_id: int) -> Row:
    """按编号查出一行完整的后台航班数据。新增、修改之后用它把最新数据读回来，原因有两个：
      1. 剩余座位是触发器在数据库里改的，Python 里的 flight 对象不知道它变了
      2. 响应里要的航司代码、机场代码在别的表里，flight 对象上没有
    """
    return (await db.execute(admin_flight_query().where(Flight.flight_id == flight_id))).one()


async def check_flight(db: AsyncSession, data: FlightIn, exclude_id: int | None = None) -> None:
    """新增和修改共用的检查：数据库约束管不到的，或者能给出更具体提示的。"""
    # 1. 航空公司要存在，而且航班号要以它的二字码开头：Garuda（GA）的航班号是 GA874，不能是 JT874
    airline = await db.get(Airline, data.airline_id)
    if airline is None:
        # 400 而不是 404：地址没错，是请求体里引用了一个不存在的编号。
        # 和 core/errors.py 里外键错误 1216 的处理一致：出发地、目的地填了不存在的编号，就由外键拦下，同样是 400
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Airline not found")
    if not data.flight_no.startswith(airline.code):
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"Flight number must start with the airline code {airline.code}")

    # 2. 同一个航班号、同一个起飞时间只能有一班（唯一约束 uq_flights_no_time）。先查，给出具体提示
    stmt = select(Flight.flight_id).where(Flight.flight_no == data.flight_no,
                                          Flight.depart_time == data.depart_time)
    if exclude_id is not None:
        stmt = stmt.where(Flight.flight_id != exclude_id)
    if await db.scalar(stmt) is not None:
        # :%Y-%m-%d %H:%M 是 f-string 里的时间格式，输出 2026-11-05 08:00
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Flight {data.flight_no} already departs at {data.depart_time:%Y-%m-%d %H:%M}")


async def create_flight(db: AsyncSession, data: FlightIn) -> Row:
    # 新航班必须在将来起飞，防止管理员选错年份。（后端和 MySQL 在同一台电脑上，datetime.now() 和 NOW() 是同一个时钟）
    # 修改时不检查这一条：已经飞过的老航班，也要能修正笔误后保存
    if data.depart_time <= datetime.now():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Departure must be in the future")
    await check_flight(db, data)
    flight = Flight(**data.model_dump())
    db.add(flight)
    # INSERT 时触发器把剩余座位设成总座位。到达早于起飞、出发地等于目的地，在这里被 CHECK 约束拒绝 → 400
    await db.commit()
    return await get_admin_flight(db, flight.flight_id)


async def update_flight(db: AsyncSession, flight_id: int, data: FlightIn) -> Row:
    flight = await get_or_404(db, Flight, flight_id, "Flight")
    await check_flight(db, data, exclude_id=flight_id)
    apply_changes(flight, data)
    # SQLAlchemy 只 UPDATE 真正变了的列。总座位变了，触发器就让剩余座位跟着加减；
    # 改得比已售还少，CHECK 约束 chk_flights_seats 拒绝，返回 400 "Total seats cannot be lower than the seats already sold"
    await db.commit()
    return await get_admin_flight(db, flight_id)


async def set_flight_active(db: AsyncSession, flight_id: int, is_active: bool) -> None:
    """停用或启用。停用后前台搜不到、也订不了（触发器 trg_flight_bookings_before_insert 会拒绝）；
    已经订了这个航班的订单不受影响。"""
    flight = await get_or_404(db, Flight, flight_id, "Flight")
    flight.is_active = is_active
    await db.commit()


async def delete_flight(db: AsyncSession, flight_id: int) -> None:
    """只有从来没被订过的航班能删。被订过的（包括订单后来取消了的）删了会让历史订单查不到航班，
    外键也不允许，只能停用。"""
    flight = await get_or_404(db, Flight, flight_id, "Flight")
    bookings = await db.scalar(
        select(func.count()).select_from(FlightBooking).where(FlightBooking.flight_id == flight_id)
    )
    if bookings:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete flight {flight.flight_no}: it is used by "
                            f"{count_text(bookings, 'booking')}; deactivate it instead")
    await db.delete(flight)
    await db.commit()


# =====================================================================
# 酒店
#
# 酒店没有删除接口（开发文档第 8 节）：酒店被历史订单间接引用着（订单 → 房型 → 酒店），只能停用。
# =====================================================================

async def list_hotels(db: AsyncSession) -> list:
    """全部酒店（包括停用的），每家带城市名和房型数，按编号排。

    房型数的写法和航空公司的航班数一样：LEFT JOIN + COUNT(房型编号)，还没加房型的新酒店得到 0。
    GROUP BY 只写酒店编号就够了：城市名通过「酒店 → 城市编号 → 城市」能唯一确定，
    MySQL 能识别出这种依赖关系，不要求把 city 也写进 GROUP BY。
    """
    stmt = (
        select(Hotel.hotel_id, Hotel.name, Hotel.destination_id, Destination.city, Hotel.star_rating,
               func.count(RoomType.room_type_id).label("room_type_count"), Hotel.is_active)
        .join(Destination, Destination.destination_id == Hotel.destination_id)
        .outerjoin(RoomType, RoomType.hotel_id == Hotel.hotel_id)
        .group_by(Hotel.hotel_id)
        .order_by(Hotel.hotel_id)
    )
    return (await db.execute(stmt)).all()


async def get_admin_hotel(db: AsyncSession, hotel_id: int) -> dict:
    """酒店详情 + 全部房型。写法和前台的 get_package 一样：先查主体，再查子表，拼成一个字典。"""
    row = (await db.execute(
        select(Hotel.hotel_id, Hotel.destination_id, Hotel.name, Hotel.address, Hotel.star_rating,
               Hotel.description, Hotel.image_url, Hotel.is_active)
        .where(Hotel.hotel_id == hotel_id)
    )).one_or_none()  # 查到一行就返回那一行，查不到返回 None（.one() 查不到会报错）
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hotel not found")

    room_types = (await db.scalars(
        select(RoomType).where(RoomType.hotel_id == hotel_id).order_by(RoomType.price_per_night, RoomType.room_type_id)
    )).all()
    # row._mapping 把查询结果的一行变成「列名 → 值」的字典，再加上 room_types 这一项
    return {**row._mapping, "room_types": room_types}


async def create_hotel(db: AsyncSession, data: HotelIn) -> dict:
    hotel = Hotel(**data.model_dump())
    db.add(hotel)
    # 城市编号不存在时，外键 fk_hotels_destination 拒绝（1216）→ core/errors.py → 400；星级由 Pydantic 先挡住
    await db.commit()
    # 返回详情格式（房型列表是空的），前端拿到 hotel_id 后跳到编辑页去加房型
    return await get_admin_hotel(db, hotel.hotel_id)


async def update_hotel(db: AsyncSession, hotel_id: int, data: HotelIn) -> dict:
    hotel = await get_or_404(db, Hotel, hotel_id, "Hotel")
    apply_changes(hotel, data)
    await db.commit()
    return await get_admin_hotel(db, hotel_id)


async def set_hotel_active(db: AsyncSession, hotel_id: int, is_active: bool) -> None:
    """停用后前台搜不到，下单时触发器 trg_hotel_bookings_before_insert 也会拒绝；已有的订单不受影响。"""
    hotel = await get_or_404(db, Hotel, hotel_id, "Hotel")
    hotel.is_active = is_active
    await db.commit()


# =====================================================================
# 房型
# =====================================================================

async def check_room_type_name(db: AsyncSession, hotel_id: int, name: str, exclude_id: int | None = None) -> None:
    """同一家酒店里房型不能重名，否则客户在详情页分不清两个 "Deluxe"。
    数据库没有这条唯一约束，只在这里检查（不同酒店之间可以重名）。"""
    stmt = select(RoomType.room_type_id).where(RoomType.hotel_id == hotel_id, RoomType.name == name)
    if exclude_id is not None:
        stmt = stmt.where(RoomType.room_type_id != exclude_id)
    if await db.scalar(stmt) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This hotel already has a room type called {name}")


async def busiest_night(db: AsyncSession, room_type_id: int) -> tuple[int, date | None]:
    """从今晚开始往后，这种房型订出去最多的那一晚：返回 (那一晚订出去几间, 哪一晚)。没人订返回 (0, None)。

    为什么要算这个：房型的「剩余间数」不存在表里，是按「总间数 - 那一晚已订间数」实时算的（报告 Q3）。
    如果管理员把总间数改得比某一晚已经订出去的还少，那一晚的剩余就成了负数，等于超卖。
    航班有 CHECK 约束兜底（剩余座位是表里的一列），房型没有这样的列，只能由后端检查。

    做法和触发器一样逐晚数，只是在 Python 里数：取出今晚以后还没结束的有效住宿，
    把每一晚的间数加进字典 {日期: 间数}，最后取最大的那一晚。数据量很小（一种房型的订单），直接遍历就行。
    """
    today = date.today()
    stays = (await db.execute(
        select(HotelBooking.check_in, HotelBooking.check_out, HotelBooking.num_rooms)
        .join(Booking, Booking.booking_id == HotelBooking.booking_id)
        .where(HotelBooking.room_type_id == room_type_id,
               Booking.status != "cancelled",      # 取消的订单不占房
               HotelBooking.check_out > today)     # 今天之前就退房的不用管
    )).all()

    rooms_by_night: dict[date, int] = {}
    for check_in, check_out, num_rooms in stays:
        night = max(check_in, today)  # 已经住进去的，只从今晚开始算
        while night < check_out:      # 退房那天早上就走了，不算一晚
            rooms_by_night[night] = rooms_by_night.get(night, 0) + num_rooms
            night += timedelta(days=1)

    if not rooms_by_night:
        return 0, None
    # max(字典, key=字典.get)：按值比大小，返回值最大的那个键（日期）
    night = max(rooms_by_night, key=rooms_by_night.get)
    return rooms_by_night[night], night


async def create_room_type(db: AsyncSession, hotel_id: int, data: RoomTypeIn) -> RoomType:
    await get_or_404(db, Hotel, hotel_id, "Hotel")  # 地址里的酒店不存在 → 404
    await check_room_type_name(db, hotel_id, data.name)
    room = RoomType(hotel_id=hotel_id, **data.model_dump())
    db.add(room)
    await db.commit()
    return room


async def update_room_type(db: AsyncSession, room_type_id: int, data: RoomTypeIn) -> RoomType:
    # for_update=True：先锁住这个房型再检查。下单的触发器也会先锁房型（FOR UPDATE OF rt）再数房间，
    # 所以「检查已订间数 → 改总间数」和「有人同时下单」不会交错：
    #   别人先下单 → 我们等他提交，然后数到的已订间数里包括他那一单；
    #   我们先锁住 → 他的触发器等我们提交，然后读到的是新的总间数。
    room = await get_or_404(db, RoomType, room_type_id, "Room type", for_update=True)
    await check_room_type_name(db, room.hotel_id, data.name, exclude_id=room_type_id)

    booked, night = await busiest_night(db, room_type_id)
    if data.total_rooms < booked:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"{count_text(booked, 'room')} already booked on {night}; "
                            f"total rooms cannot be lower than that")

    apply_changes(room, data)
    await db.commit()
    return room


async def delete_room_type(db: AsyncSession, room_type_id: int) -> None:
    """被订过的房型不能删（历史订单要能查到住的是什么房），没被订过的可以删。"""
    room = await get_or_404(db, RoomType, room_type_id, "Room type")
    bookings = await db.scalar(
        select(func.count()).select_from(HotelBooking).where(HotelBooking.room_type_id == room_type_id)
    )
    if bookings:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete room type {room.name}: it is used by {count_text(bookings, 'booking')}")
    await db.delete(room)
    await db.commit()


# =====================================================================
# 套餐
#
# 和酒店一样没有删除接口，只能停用。
# =====================================================================

async def list_packages(db: AsyncSession) -> list:
    """全部套餐（包括停用的），每个带城市名和出发日期期数，按编号排。写法同 list_hotels。"""
    stmt = (
        select(TourPackage.package_id, TourPackage.title, TourPackage.destination_id, Destination.city,
               TourPackage.duration_days, TourPackage.base_price, TourPackage.image_url,
               func.count(PackageSchedule.schedule_id).label("schedule_count"), TourPackage.is_active)
        .join(Destination, Destination.destination_id == TourPackage.destination_id)
        .outerjoin(PackageSchedule, PackageSchedule.package_id == TourPackage.package_id)
        .group_by(TourPackage.package_id)
        .order_by(TourPackage.package_id)
    )
    return (await db.execute(stmt)).all()


async def get_admin_package(db: AsyncSession, package_id: int) -> dict:
    """套餐详情 + 全部出发日期（包括已经出发的，按日期排）。"""
    row = (await db.execute(
        select(TourPackage.package_id, TourPackage.destination_id, TourPackage.title, TourPackage.description,
               TourPackage.itinerary, TourPackage.duration_days, TourPackage.base_price, TourPackage.image_url,
               TourPackage.is_active)
        .where(TourPackage.package_id == package_id)
    )).one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package not found")

    schedules = (await db.scalars(
        select(PackageSchedule).where(PackageSchedule.package_id == package_id).order_by(PackageSchedule.start_date)
    )).all()
    return {**row._mapping, "schedules": schedules}


async def create_package(db: AsyncSession, data: PackageIn) -> dict:
    package = TourPackage(**data.model_dump())
    db.add(package)
    await db.commit()  # 目的地编号不存在 → 外键拒绝 → 400
    return await get_admin_package(db, package.package_id)


async def update_package(db: AsyncSession, package_id: int, data: PackageIn) -> dict:
    """修改套餐。注意：改了天数，已有出发日期的长度不会跟着变；
    以后修改那些出发日期时，check_schedule 会要求把结束日期改成和新天数一致。"""
    package = await get_or_404(db, TourPackage, package_id, "Package")
    apply_changes(package, data)
    await db.commit()
    return await get_admin_package(db, package_id)


async def set_package_active(db: AsyncSession, package_id: int, is_active: bool) -> None:
    """停用后前台列表里不显示，下单时触发器 trg_package_bookings_before_insert 也会拒绝。"""
    package = await get_or_404(db, TourPackage, package_id, "Package")
    package.is_active = is_active
    await db.commit()


# =====================================================================
# 出发日期
#
# 剩余名额 available_slots 和航班的剩余座位一样，只由触发器维护：
#   新增时等于总名额；改总名额时跟着加减；改得比已售还少 → CHECK 约束 chk_schedules_slots → 400。
# =====================================================================

async def check_schedule(db: AsyncSession, package: TourPackage, data: ScheduleIn,
                         exclude_id: int | None = None) -> None:
    """新增和修改共用的检查。"""
    # 1. 每一期的长度必须等于套餐天数：5 天的套餐，11 月 1 日出发就是 11 月 5 日结束。
    #    timedelta(days=n)：n 天的时间长度，日期加上它就是 n 天以后
    expected_end = data.start_date + timedelta(days=package.duration_days - 1)
    if data.end_date != expected_end:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"This package lasts {count_text(package.duration_days, 'day')}, "
                            f"so a departure on {data.start_date} must end on {expected_end}")

    # 2. 同一个套餐同一天只能有一期，否则客户在详情页看到两个一模一样的日期
    stmt = select(PackageSchedule.schedule_id).where(PackageSchedule.package_id == package.package_id,
                                                     PackageSchedule.start_date == data.start_date)
    if exclude_id is not None:
        stmt = stmt.where(PackageSchedule.schedule_id != exclude_id)
    if await db.scalar(stmt) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This package already has a departure on {data.start_date}")


async def create_schedule(db: AsyncSession, package_id: int, data: ScheduleIn) -> PackageSchedule:
    package = await get_or_404(db, TourPackage, package_id, "Package")
    # 新的一期必须在今天以后出发：下单的触发器只接受 start_date > CURDATE() 的出发日期，
    # 今天或以前出发的一期加了也没人能订。（修改时不查这条，理由同航班：老数据也要能修正笔误）
    if data.start_date <= date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "A new departure must start after today")
    await check_schedule(db, package, data)

    schedule = PackageSchedule(package_id=package_id, **data.model_dump())
    db.add(schedule)
    await db.commit()
    # 剩余名额是触发器在 INSERT 时设的，Python 里的对象还是默认值 0。
    # refresh：重新 SELECT 这一行，把数据库里的最新值读回对象上
    await db.refresh(schedule)
    return schedule


async def update_schedule(db: AsyncSession, schedule_id: int, data: ScheduleIn) -> PackageSchedule:
    schedule = await get_or_404(db, PackageSchedule, schedule_id, "Departure")
    package = await db.get(TourPackage, schedule.package_id)  # 要用它的天数
    await check_schedule(db, package, data, exclude_id=schedule_id)
    apply_changes(schedule, data)
    await db.commit()     # 总名额变了，触发器调整剩余名额；少于已售 → 400
    await db.refresh(schedule)
    return schedule


async def delete_schedule(db: AsyncSession, schedule_id: int) -> None:
    """被订过的出发日期不能删（包括订单后来取消了的），没被订过的可以删。"""
    schedule = await get_or_404(db, PackageSchedule, schedule_id, "Departure")
    bookings = await db.scalar(
        select(func.count()).select_from(PackageBooking).where(PackageBooking.schedule_id == schedule_id)
    )
    if bookings:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete the departure on {schedule.start_date}: "
                            f"it is used by {count_text(bookings, 'booking')}")
    await db.delete(schedule)
    await db.commit()
