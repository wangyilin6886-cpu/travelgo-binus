# =====================================================================
# services/booking_service.py —— 下单、付款、取消、我的订单、订单详情、写评价
#
# 这是整个系统最重要的模块。分工（开发文档第 2、7 节）：
#   数据库的触发器和存储过程负责：座位 / 名额 / 房间够不够、订单状态怎么变、付款金额对不对、
#     能不能取消、能不能评价。这些规则后端一条都不重复写，被拒绝时 MySQL 报 1644，
#     core/errors.py 把它翻译成 409 + 触发器写的那句英文。
#   后端负责数据库管不到的规则：至少订一项、护照号不重复、价格从数据库读、住得下、
#     同一护照号的身份要一致；以及「谁能看哪个订单」、把多张表拼成前端要的样子。
#
# 事务：下单要往最多 7 张表里插数据，必须「要么全成功，要么全不做」。
#   会话从 get_db 拿到时就处在一个事务里，所有改动在 commit() 时一起生效；
#   中途任何一步出错就 rollback()，前面插入的行、触发器扣掉的座位全部撤销。
# =====================================================================

import secrets
from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models import (Airline, Booking, Destination, Flight, FlightBooking, Hotel, HotelBooking,
                        PackageBooking, PackageSchedule, Payment, Review, RoomType, TourPackage, Traveler,
                        User, booking_travelers)
from app.schemas.booking import BookingCreate, PaymentCreate, ReviewCreate
from app.services.catalog_service import check_stay


def new_booking_code() -> str:
    """给客户看的订单号：BK + 日期 + 6 位随机十六进制，如 BK20261017A3F9C2。
    secrets 是专门生成「不可预测」随机数的模块；订单号不能是连续编号，否则别人能猜出别的订单号。
    万一撞上已有的订单号（概率约一千六百万分之一），唯一约束会拒绝，返回 409，客户重试即可。"""
    return f"BK{date.today():%Y%m%d}{secrets.token_hex(3).upper()}"


# =====================================================================
# 下单（报告 Q6）
# =====================================================================

async def create_booking(db: AsyncSession, user: User, data: BookingCreate) -> Booking:
    # ---------- 第 1 步：不用查数据库就能判断的规则，先检查，不对直接 400 ----------
    if not (data.flights or data.hotels or data.packages):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "A booking needs at least one flight, hotel or package")

    people = len(data.travelers)  # 旅客人数 = 机票乘客数 = 套餐人数
    # 集合（set）会自动去重：去重后数量变少，说明有护照号重复
    if len({t.passport_no for t in data.travelers}) != people:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Each traveler needs a different passport number")

    # 同一个航班、同一期套餐在一个订单里只能出现一次（数据库也有唯一约束，这里先给出更明确的提示）
    flight_ids = [i.flight_id for i in data.flights]
    if len(set(flight_ids)) != len(flight_ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The same flight is listed more than once")
    schedule_ids = [i.schedule_id for i in data.packages]
    if len(set(schedule_ids)) != len(schedule_ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The same departure is listed more than once")

    # 酒店日期：入住不能是过去，住 1–30 晚。和酒店搜索用同一个检查函数，规则保持一致
    for item in data.hotels:
        check_stay(item.check_in, item.check_out)

    # ---------- 第 2 步：在一个事务里组装订单 ----------
    try:
        booking = Booking(booking_code=new_booking_code(), user_id=user.user_id)
        db.add(booking)  # 只是交给会话，还没发 SQL（会话关了 autoflush）

        # 旅客：同一个护照号在 travelers 表里只有一行，多个订单共用。
        # 已有就复用那一行；没有就新建。已有但姓名或生日对不上，说明填错了或冒用别人的护照，拒绝
        for t in data.travelers:
            traveler = await db.scalar(select(Traveler).where(Traveler.passport_no == t.passport_no))
            if traveler is None:
                # model_dump() 把 Pydantic 模型变成字典；**字典 展开成关键字参数：
                # Traveler(full_name=..., passport_no=..., date_of_birth=...)
                traveler = Traveler(**t.model_dump())
            elif (traveler.full_name.lower(), traveler.date_of_birth) != (t.full_name.lower(), t.date_of_birth):
                raise HTTPException(status.HTTP_409_CONFLICT,
                                    f"Passport {t.passport_no} is registered with different details")
            # 加进订单的旅客列表：commit 时自动插入新旅客，并往 booking_travelers 插一行关联
            booking.travelers.append(traveler)

        total = Decimal("0")

        # 三种明细都按编号从小到大处理（sorted）。为什么要排序：
        # 触发器会锁住订到的航班 / 出发日期 / 房型那一行，直到提交。
        # 如果订单 A 先锁航班 5 再锁航班 8，订单 B 先锁 8 再锁 5，两边会互相等对方放锁（死锁）。
        # 大家都按「小的先锁」的顺序来，就不会出现互相等待。

        # 机票：价格从数据库读，人数 = 旅客人数。前端传来的价格一概不用
        for item in sorted(data.flights, key=lambda i: i.flight_id):
            # db.get(模型, 主键)：按主键查一行，查不到返回 None
            flight = await db.get(Flight, item.flight_id)
            if flight is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"Flight {item.flight_id} not found")
            subtotal = flight.price * people
            # 这里不检查座位够不够、航班是否停用或已起飞：插入时触发器会检查并扣座位
            booking.flights.append(FlightBooking(
                flight_id=flight.flight_id, num_passengers=people, subtotal=subtotal))
            total += subtotal

        # 酒店：按房型、入住日期排序；晚数 × 每晚价格 × 间数
        for item in sorted(data.hotels, key=lambda i: (i.room_type_id, i.check_in)):
            room = await db.get(RoomType, item.room_type_id)
            if room is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"Room type {item.room_type_id} not found")
            # 每间最多住 capacity 人，订的间数要能住下全部旅客
            if room.capacity * item.num_rooms < people:
                raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                    f"{item.num_rooms} {room.name} room(s) cannot fit {people} travelers")
            nights = (item.check_out - item.check_in).days
            subtotal = room.price_per_night * nights * item.num_rooms
            # 每一晚还有没有空房由触发器逐晚检查
            booking.hotels.append(HotelBooking(
                room_type_id=room.room_type_id, check_in=item.check_in, check_out=item.check_out,
                num_rooms=item.num_rooms, subtotal=subtotal))
            total += subtotal

        # 套餐：出发日期表里没有价格，价格在套餐表，所以 JOIN 一下取出 base_price
        for item in sorted(data.packages, key=lambda i: i.schedule_id):
            row = (await db.execute(
                select(PackageSchedule.schedule_id, TourPackage.base_price)
                .join(TourPackage, TourPackage.package_id == PackageSchedule.package_id)
                .where(PackageSchedule.schedule_id == item.schedule_id)
            )).first()
            if row is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"Departure {item.schedule_id} not found")
            subtotal = row.base_price * people
            booking.packages.append(PackageBooking(
                schedule_id=row.schedule_id, num_people=people, subtotal=subtotal))
            total += subtotal

        booking.total_amount = total

        # flush：把上面攒着的 INSERT 全部发给 MySQL（还没提交）。触发器在这里逐行执行：
        # 检查并扣座位、名额，逐晚检查房间。有一项不够就报 1644，直接跳到下面的 except
        await db.flush()
        # commit：提交事务，订单、明细、旅客、扣掉的座位一起生效
        await db.commit()
    except Exception:
        # 任何错误（我们自己抛的 HTTPException、触发器的 1644、网络问题）都先回滚：
        # 已经插入的订单、新旅客、触发器扣掉的座位全部撤销，数据库回到下单前的样子
        await db.rollback()
        # raise 不带参数：把刚才的错误原样继续往外抛。
        # HTTPException 由 FastAPI 返回给前端；MySQL 错误由 core/errors.py 翻译成 409
        raise

    # created_at 是 MySQL 填的（DEFAULT CURRENT_TIMESTAMP），内存里的对象还没有，重新读一次
    await db.refresh(booking)
    return booking


# =====================================================================
# 付款（报告 Q7）、取消（报告 Q8）
# =====================================================================

async def get_own_booking(db: AsyncSession, user: User, booking_id: int) -> Booking:
    """取出当前用户自己的订单。不存在、或者是别人的，都返回 404：
    不说「这是别人的订单」，免得别人拿编号挨个试，探出系统里有哪些订单。"""
    booking = await db.get(Booking, booking_id)
    if booking is None or booking.user_id != user.user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return booking


async def pay_booking(db: AsyncSession, user: User, booking_id: int, data: PaymentCreate) -> Booking:
    """模拟付款：插入一条付款记录，剩下的交给触发器。"""
    booking = await get_own_booking(db, user, booking_id)
    # 金额就是订单总额，由后端填。触发器 trg_payments_before_insert 检查：
    #   订单必须是 pending（已付过、已取消都会被拒绝 → 409），金额必须等于总额
    db.add(Payment(booking_id=booking.booking_id, amount=booking.total_amount,
                   method=data.method, status=data.result))
    # 提交时触发器 trg_payments_after_insert 执行：付款成功就把订单改成 confirmed；失败什么也不做
    await db.commit()
    # 订单状态是触发器改的，内存里的 booking.status 还是旧的 pending，要重新从数据库读
    await db.refresh(booking)
    return booking


async def cancel_booking(db: AsyncSession, user: User, booking_id: int) -> None:
    """取消订单：调用存储过程 sp_cancel_booking。

    规则全在存储过程里：订单存在、是自己的（管理员除外）、状态是 pending 或 confirmed、
    客户只能在行程开始前取消。不满足时它报 1644 → 409，detail 就是原因。
    改成 cancelled 之后，触发器 trg_bookings_after_update 把座位和名额还回去。
    """
    await db.execute(text("CALL sp_cancel_booking(:booking_id, :user_id, :is_admin)"),
                     {"booking_id": booking_id, "user_id": user.user_id, "is_admin": user.role == "admin"})
    # 存储过程里没有 COMMIT（见 05_procedures.sql 的说明），由这里统一提交
    await db.commit()


# =====================================================================
# 我的订单（报告 Q9）
# =====================================================================

# 和 report_queries.sql 的 Q9 相比：
#   多了可选的状态筛选 (:status IS NULL OR …)，以及分页用的 LIMIT / OFFSET；
#   排序多加 booking_id，同一秒下的两个订单顺序也固定。
# 这条查询用了视图和 GROUP_CONCAT，用 text() 直接执行原 SQL，和报告保持同一份。
MY_BOOKINGS_SQL = text("""
SELECT b.booking_id, b.booking_code, b.created_at, b.status, b.total_amount,
       GROUP_CONCAT(DISTINCT i.item_type ORDER BY i.item_type) AS item_types,
       MIN(i.start_date) AS trip_start, MAX(i.end_date) AS trip_end,
       COUNT(DISTINCT bt.traveler_id) AS travelers
  FROM bookings b
  JOIN v_booking_items i    ON i.booking_id = b.booking_id
  JOIN booking_travelers bt ON bt.booking_id = b.booking_id
 WHERE b.user_id = :user_id
   AND (:status IS NULL OR b.status = :status)
 GROUP BY b.booking_id
 ORDER BY b.created_at DESC, b.booking_id DESC
 LIMIT :limit OFFSET :offset
""")

# 分页还要总条数。上面那条带 GROUP BY，直接数订单表就行（每个订单都有明细和旅客，条数一样）
MY_BOOKINGS_COUNT_SQL = text("""
SELECT COUNT(*) FROM bookings b
 WHERE b.user_id = :user_id
   AND (:status IS NULL OR b.status = :status)
""")


async def my_bookings(db: AsyncSession, user: User, booking_status: str | None, page: int, size: int) -> dict:
    params = {"user_id": user.user_id, "status": booking_status}
    total = await db.scalar(MY_BOOKINGS_COUNT_SQL, params)
    # {**params, ...}：在原字典的基础上再加两个键，生成一个新字典
    rows = (await db.execute(MY_BOOKINGS_SQL, {**params, "limit": size, "offset": (page - 1) * size})).all()
    return {"items": rows, "total": total, "page": page, "size": size}


# =====================================================================
# 订单详情
# =====================================================================

# 航班要同时取出发、到达两个机场代码，destinations 要 JOIN 两次，用两个别名区分（同 catalog_service）
Origin = aliased(Destination, name="o")
Dest = aliased(Destination, name="d")


async def get_booking_detail(db: AsyncSession, user: User, booking_id: int) -> dict:
    """订单详情：本人或管理员能看。返回值的结构对应 schemas/booking.py 的 BookingDetailOut。

    订单分散在 6 张表里，这里分 5 次查询：机票、酒店、套餐、旅客、付款，最后拼成一个字典。
    每次查询都用 select() 明确写出 JOIN，不用 booking.flights 这种关系属性
    （异步会话不能懒加载，读没加载过的关系会报 MissingGreenlet）。
    """
    booking = await db.get(Booking, booking_id)
    is_admin = user.role == "admin"
    if booking is None or (booking.user_id != user.user_id and not is_admin):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")

    # 机票：明细 → 航班 → 航空公司、出发机场、到达机场。
    # select_from(FlightBooking)：明确从明细表开始 JOIN（SELECT 的第一列是航班表的，不写的话会从航班表开始）
    flights = (await db.execute(
        select(Flight.flight_id, Flight.flight_no, Airline.name.label("airline"),
               Origin.airport_code.label("origin"), Dest.airport_code.label("destination"),
               Flight.depart_time, Flight.arrive_time, FlightBooking.num_passengers, FlightBooking.subtotal)
        .select_from(FlightBooking)
        .join(Flight, Flight.flight_id == FlightBooking.flight_id)
        .join(Airline, Airline.airline_id == Flight.airline_id)
        .join(Origin, Origin.destination_id == Flight.origin_id)
        .join(Dest, Dest.destination_id == Flight.dest_id)
        .where(FlightBooking.booking_id == booking_id)
        .order_by(Flight.depart_time)
    )).all()

    # 酒店：明细 → 房型 → 酒店
    hotels = (await db.execute(
        select(Hotel.hotel_id, Hotel.name.label("hotel_name"), RoomType.name.label("room_type"),
               HotelBooking.check_in, HotelBooking.check_out, HotelBooking.num_rooms, HotelBooking.subtotal)
        .select_from(HotelBooking)
        .join(RoomType, RoomType.room_type_id == HotelBooking.room_type_id)
        .join(Hotel, Hotel.hotel_id == RoomType.hotel_id)
        .where(HotelBooking.booking_id == booking_id)
        .order_by(HotelBooking.check_in)
    )).all()

    # 套餐：明细 → 出发日期 → 套餐
    package_rows = (await db.execute(
        select(PackageSchedule.schedule_id, TourPackage.package_id, TourPackage.title,
               PackageSchedule.start_date, PackageSchedule.end_date,
               PackageBooking.num_people, PackageBooking.subtotal)
        .select_from(PackageBooking)
        .join(PackageSchedule, PackageSchedule.schedule_id == PackageBooking.schedule_id)
        .join(TourPackage, TourPackage.package_id == PackageSchedule.package_id)
        .where(PackageBooking.booking_id == booking_id)
        .order_by(PackageSchedule.start_date)
    )).all()

    # can_review：订单已完成，而且下单的客户还没评过这个套餐。
    # 先查出这位客户评过的全部套餐编号，放进集合，再逐个判断「在不在里面」
    reviewed = set(await db.scalars(select(Review.package_id).where(Review.user_id == booking.user_id)))
    packages = [
        # 查询结果的行不能修改，所以转成字典（._mapping），再加上 can_review 这一项
        {**row._mapping, "can_review": booking.status == "completed" and row.package_id not in reviewed}
        for row in package_rows
    ]

    # 旅客：经过关联表 booking_travelers 找到这个订单的旅客
    travelers = (await db.scalars(
        select(Traveler)
        .join(booking_travelers, booking_travelers.c.traveler_id == Traveler.traveler_id)
        .where(booking_travelers.c.booking_id == booking_id)
        .order_by(Traveler.traveler_id)
    )).all()

    # 付款记录：按时间先后，失败的也列出来
    payments = (await db.scalars(
        select(Payment).where(Payment.booking_id == booking_id).order_by(Payment.paid_at, Payment.payment_id)
    )).all()

    # can_cancel：和存储过程 sp_cancel_booking 的规则一致，前端据此决定显不显示「取消」按钮。
    # 真正取消时存储过程还会再检查一遍，这里只是为了界面友好。
    #   状态必须是 pending 或 confirmed；
    #   客户只能在第一项行程开始之前取消（最早的开始日期在今天之后），管理员不受限
    start_dates = ([f.depart_time.date() for f in flights] + [h.check_in for h in hotels]
                   + [p.start_date for p in package_rows])
    can_cancel = booking.status in ("pending", "confirmed") and (is_admin or min(start_dates) > date.today())

    return {
        "booking_id": booking.booking_id,
        "booking_code": booking.booking_code,
        "status": booking.status,
        "total_amount": booking.total_amount,
        "created_at": booking.created_at,
        "can_cancel": can_cancel,
        "flights": flights,
        "hotels": hotels,
        "packages": packages,
        "travelers": travelers,
        "payments": payments,
    }


# =====================================================================
# 写评价
# =====================================================================

async def create_review(db: AsyncSession, user: User, data: ReviewCreate) -> Review:
    # 已经评过：先查一次，给出明确的提示。不查的话唯一约束也会拒绝（1062），只是提示笼统
    reviewed = await db.scalar(
        select(Review.review_id).where(Review.user_id == user.user_id, Review.package_id == data.package_id))
    if reviewed:
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already reviewed this package")

    review = Review(user_id=user.user_id, package_id=data.package_id, rating=data.rating, comment=data.comment)
    db.add(review)
    # 触发器 trg_reviews_before_insert 检查资格：这位客户要有一个包含这个套餐、已完成的订单，
    # 否则报 1644 → 409 "You can review a package only after completing a trip with it"
    await db.commit()
    return review
