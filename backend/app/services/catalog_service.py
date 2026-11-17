# =====================================================================
# services/catalog_service.py —— 前台查询：目的地、航班、酒店、套餐、评价
#
# 路由（routers/catalog.py）只负责收参数，查询都写在这里。全部是只读查询，不需要 commit。
#
# 两种写查询的方式，这个文件里都有：
#   1. ORM 的 select()：用 Python 拼查询，适合普通的筛选、JOIN、排序、分页。
#      条件可以按参数「有就加、没有就不加」，比拼 SQL 字符串安全、清楚。
#   2. text("原生 SQL")：直接执行写好的 SQL。用在 Q2、Q3、Q14 这种用了递归 CTE、派生表的复杂查询：
#      用 ORM 写会很绕，而且报告要交 SQL 原文，这样代码里执行的和报告里的是同一份（开发文档第 7 节）。
#      SQL 里的参数写成 :名字，执行时用字典传值。千万不要用 f-string 把值拼进 SQL：
#      用户在参数里填 "1 OR 1=1" 之类的内容就能改掉你的 SQL（SQL 注入）。
#      :名字 的写法由驱动负责转义，用户填什么都只会被当成一个值。
#
# 查询结果：
#   select(模型)      → db.scalars(...) 得到模型对象列表
#   select(列, 列…)   → db.execute(...) 得到「行」（Row），用 row.列名 取值
#   text(SQL)         → db.execute(...) 同样得到行，列名就是 SQL 里 SELECT 的名字或 AS 别名
# 行和对象都能直接交给响应模型（from_attributes=True 按属性名取值）。
# =====================================================================

from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.pagination import paginate
from app.models import (Airline, Destination, Flight, Hotel, PackageSchedule, PackageStats, Review,
                        TourPackage, User)

# 住宿最多 30 晚：和下单时的规则一致（开发文档第 7 节），搜不到下单时会被拒绝的组合
MAX_NIGHTS = 30


# =====================================================================
# 目的地、航空公司
# =====================================================================

async def list_destinations(db: AsyncSession) -> list[Destination]:
    """全部目的地，按城市名排序（下拉框用）。"""
    # select(Destination)：SELECT destinations.* FROM destinations
    # db.scalars(...)：每行取第一列——这里第一列就是一个 Destination 对象；.all() 变成列表
    return (await db.scalars(select(Destination).order_by(Destination.city))).all()


# 报告 Q14：热门目的地。和 report_queries.sql 的区别：
#   多取了 destination_id、description、image_url（首页卡片要用）；LIMIT 由参数决定（报告里是 5）。
#   GROUP BY d.destination_id 之后能直接 SELECT d.city 等列：destination_id 是主键，
#   同一个 destination_id 只对应一个城市名，MySQL 认可这种「由主键决定」的列。
POPULAR_DESTINATIONS_SQL = text("""
SELECT d.destination_id, d.city, d.country, d.description, d.image_url,
       COUNT(DISTINCT x.booking_id) AS bookings
  FROM (
        SELECT fb.booking_id, f.dest_id AS destination_id
          FROM flight_bookings fb JOIN flights f ON f.flight_id = fb.flight_id
        UNION ALL
        SELECT hb.booking_id, h.destination_id
          FROM hotel_bookings hb
          JOIN room_types rt ON rt.room_type_id = hb.room_type_id
          JOIN hotels h      ON h.hotel_id = rt.hotel_id
        UNION ALL
        SELECT pb.booking_id, p.destination_id
          FROM package_bookings pb
          JOIN package_schedules s ON s.schedule_id = pb.schedule_id
          JOIN tour_packages p     ON p.package_id = s.package_id
       ) x
  JOIN bookings b     ON b.booking_id = x.booking_id AND b.status IN ('confirmed', 'completed')
  JOIN destinations d ON d.destination_id = x.destination_id
 GROUP BY d.destination_id
 ORDER BY bookings DESC, d.city
 LIMIT :limit
""")


async def popular_destinations(db: AsyncSession, limit: int):
    """被最多有效订单去过的城市（报告 Q14）。首页和后台报表都用。"""
    return (await db.execute(POPULAR_DESTINATIONS_SQL, {"limit": limit})).all()


async def list_airlines(db: AsyncSession) -> list[Airline]:
    return (await db.scalars(select(Airline).order_by(Airline.name))).all()


# =====================================================================
# 航班（报告 Q1）
# =====================================================================

# flights 表里出发地、目的地都指向 destinations。要同时取两个机场代码，就得把 destinations
# JOIN 两次，而且每次起个不同的名字，否则 SQLAlchemy 分不清哪个是哪个。
# aliased() 就是 SQL 里的表别名，等于 Q1 里的 JOIN destinations o … JOIN destinations d
Origin = aliased(Destination, name="o")
Dest = aliased(Destination, name="d")


def flight_query():
    """航班搜索和航班详情共用的查询：四表 JOIN，取出前端要的列。

    .label("airline")：给列起别名，等于 SQL 的 AS airline。
    别名要和响应模型 FlightOut 的字段名一致，FastAPI 才能按名字把值对上。
    这里每个 JOIN 都写了 ON 条件：flights 到 destinations 有两个外键，不写的话 SQLAlchemy 不知道用哪个。
    """
    return (
        select(
            Flight.flight_id,
            Airline.name.label("airline"),
            Airline.code.label("airline_code"),
            Flight.flight_no,
            Origin.airport_code.label("origin"),
            Dest.airport_code.label("destination"),
            Flight.depart_time,
            Flight.arrive_time,
            Flight.price,
            Flight.available_seats,
        )
        .join(Airline, Airline.airline_id == Flight.airline_id)
        .join(Origin, Origin.destination_id == Flight.origin_id)
        .join(Dest, Dest.destination_id == Flight.dest_id)
    )


async def search_flights(
    db: AsyncSession,
    origin_id: int,
    dest_id: int,
    day: date,
    passengers: int,
    airline_ids: list[int] | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
    sort: str,
):
    """某天从 A 飞 B、还能坐下这么多人的航班。"""
    # 日期条件写成「>= 当天 00:00 且 < 第二天 00:00」，不写 DATE(depart_time) = 某天：
    # 列外面套函数会让索引 idx_flights_search 只能用上前两列（见 report_queries.sql Q1 的说明）
    day_start = datetime.combine(day, time.min)  # 当天 00:00:00
    day_end = day_start + timedelta(days=1)      # 第二天 00:00:00

    # .where(条件1, 条件2, …)：多个条件之间是 AND
    stmt = flight_query().where(
        Flight.origin_id == origin_id,
        Flight.dest_id == dest_id,
        Flight.depart_time >= day_start,
        Flight.depart_time < day_end,
        # 已经起飞的不显示（选的是今天时，早上的航班下午就不该再出现了）；
        # func.now() 生成 SQL 的 NOW()，用的是数据库的时间，和触发器判断「已起飞」用的是同一个时钟
        Flight.depart_time > func.now(),
        # .is_(True) 生成 is_active IS true。Python 里不写 == True，这是 SQLAlchemy 的惯用写法
        Flight.is_active.is_(True),
        Flight.available_seats >= passengers,
    )

    # 可选条件：传了才加。这就是 ORM 比拼字符串方便的地方——stmt 可以一步步往上叠条件
    if airline_ids:
        stmt = stmt.where(Flight.airline_id.in_(airline_ids))  # in_：airline_id IN (1, 3)
    if min_price is not None:
        stmt = stmt.where(Flight.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Flight.price <= max_price)

    # 排序：price 按票价从低到高（默认），depart 按起飞时间；第二排序键保证顺序稳定
    if sort == "depart":
        stmt = stmt.order_by(Flight.depart_time, Flight.price)
    else:
        stmt = stmt.order_by(Flight.price, Flight.depart_time)

    return (await db.execute(stmt)).all()


async def get_flight(db: AsyncSession, flight_id: int):
    """航班详情。停用的航班前台看不到，当成不存在。"""
    stmt = flight_query().where(Flight.flight_id == flight_id, Flight.is_active.is_(True))
    # .first()：取第一行，没有结果时是 None
    flight = (await db.execute(stmt)).first()
    if flight is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Flight not found")
    return flight


# =====================================================================
# 低价日历（报告 Q20）、特价机票（报告 Q21）
# =====================================================================

# 低价日历一次显示几天
CALENDAR_DAYS = 7

# 报告 Q20：一条航线连续 7 天里，每天能订的航班的最低价和班次数。和 report_queries.sql 的区别：
#   7 天窗口的起点、终点（:start、:end）由 Python 算好传进来，因为 Python 还要用同一个起点，
#   把「这天没有航班」的日子补成空的一格（SQL 只会返回有航班的日子）。
# 日期条件和 Q1 一样写成「>= 起点 且 < 终点」的范围，索引 idx_flights_search 的三列都能用上。
# GROUP BY DATE(f.depart_time)：同一天起飞的航班分成一组，MIN 取组里最低的票价，COUNT(*) 数这组有几班。
# 其余条件和机票搜索一致（启用中、没起飞、座位够），日历上显示的价格点进去一定能搜到。
FLIGHT_CALENDAR_SQL = text("""
SELECT DATE(f.depart_time) AS day, MIN(f.price) AS min_price, COUNT(*) AS flights
  FROM flights f
 WHERE f.origin_id = :origin_id
   AND f.dest_id = :dest_id
   AND f.depart_time >= :start
   AND f.depart_time < :end
   AND f.depart_time > NOW()
   AND f.is_active = TRUE
   AND f.available_seats >= :passengers
 GROUP BY DATE(f.depart_time)
 ORDER BY day
""")


async def flight_calendar(db: AsyncSession, origin_id: int, dest_id: int, day: date, passengers: int) -> list[dict]:
    """机票结果页顶部的低价日历：以所选日期为中心的连续 7 天，每天能订的最低价。

    窗口从「所选日期的前 3 天」开始，但不早于今天（过去的日子订不了，显示出来也没用）：
      选 12 月 17 日 → 12 月 14 日到 20 日；选明天 → 今天到 6 天后。
    没有航班（或者都订满了、都起飞了）的日子也占一格，min_price 是 None。
    """
    start = max(day - timedelta(days=3), date.today())
    end = start + timedelta(days=CALENDAR_DAYS)
    params = {
        "origin_id": origin_id,
        "dest_id": dest_id,
        "passengers": passengers,
        # 传 datetime 而不是 date：和 DATETIME 类型的 depart_time 比较时两边类型一致
        "start": datetime.combine(start, time.min),
        "end": datetime.combine(end, time.min),
    }
    rows = (await db.execute(FLIGHT_CALENDAR_SQL, params)).all()

    # 查出来的只有「有航班的日子」。先变成 {日期: 那一行} 的字典，再从起点开始一天一天往后取：
    # 字典里有这天就用查出来的值，没有就补一格空的
    found = {row.day: row for row in rows}
    days = []
    for i in range(CALENDAR_DAYS):
        current = start + timedelta(days=i)
        row = found.get(current)  # 字典的 .get(键)：没有这个键时返回 None，不会报错
        days.append({
            "day": current,
            "min_price": row.min_price if row else None,
            "flights": row.flights if row else 0,
        })
    return days


# 报告 Q21：从某个城市出发，飞到每个目的地最便宜的那一班（首页「特价机票」）。
# 窗口函数 ROW_NUMBER() OVER (PARTITION BY f.dest_id ORDER BY f.price, f.depart_time)：
#   PARTITION BY 按目的地分组，组内按票价从低到高（同价时先飞的在前）编号 1、2、3……；
#   外层 WHERE x.rn = 1 只留每组编号为 1 的那一行，就是飞这个目的地最便宜的一班。
#   和 GROUP BY + MIN(price) 的区别：GROUP BY 只能算出最低价是多少，取不出「是哪一班、哪天飞」；
#   窗口函数不合并行，整行都还在，所以航班编号和起飞时间能一起取出来。
# 和 report_queries.sql 的区别：多取 image_url（首页卡片要用）；条数由参数 :limit 决定。
FLIGHT_DEALS_SQL = text("""
SELECT x.flight_id, x.dest_id AS destination_id, d.city, d.country, d.airport_code, d.image_url,
       x.price, x.depart_time
  FROM (
        SELECT f.flight_id, f.dest_id, f.price, f.depart_time,
               ROW_NUMBER() OVER (PARTITION BY f.dest_id ORDER BY f.price, f.depart_time) AS rn
          FROM flights f
         WHERE f.origin_id = :origin_id
           AND f.depart_time > NOW()
           AND f.is_active = TRUE
           AND f.available_seats > 0
       ) x
  JOIN destinations d ON d.destination_id = x.dest_id
 WHERE x.rn = 1
 ORDER BY x.price, d.city
 LIMIT :limit
""")


async def flight_deals(db: AsyncSession, origin_id: int, limit: int):
    """首页「特价机票」：从 origin_id 出发，每个目的地最便宜的一班，整体按价格从低到高（报告 Q21）。"""
    return (await db.execute(FLIGHT_DEALS_SQL, {"origin_id": origin_id, "limit": limit})).all()


# =====================================================================
# 酒店（报告 Q2、Q3）
# =====================================================================

def check_stay(check_in: date, check_out: date) -> None:
    """入住、退房日期是否合理。不合理直接返回 400，不去查数据库。"""
    if check_in < date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Check-in date is in the past")
    nights = (check_out - check_in).days  # 两个 date 相减得到 timedelta，.days 是相差的天数
    if not 1 <= nights <= MAX_NIGHTS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"A hotel stay must be 1 to {MAX_NIGHTS} nights")


# 报告 Q2：某城市在这几晚有空房、能住下这么多人的酒店。和 report_queries.sql 的区别：
#   多取 address、image_url（列表卡片要用）；
#   多两个条件：
#     rt.capacity * :rooms >= :guests          订这么多间，每间住满，能住下全部客人
#     (:min_star IS NULL OR …)                 星级筛选是可选的：参数为空时这个条件恒为真
# 逐晚算剩余房间的思路不变，见 report_queries.sql 里 Q2 的注释。
HOTEL_SEARCH_SQL = text("""
WITH RECURSIVE nights AS (
  SELECT CAST(:check_in AS DATE) AS night
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < :check_out
),
nightly AS (
  SELECT hb.room_type_id, n.night, SUM(hb.num_rooms) AS rooms_booked
    FROM nights n
    JOIN hotel_bookings hb ON hb.check_in <= n.night AND hb.check_out > n.night
    JOIN bookings b        ON b.booking_id = hb.booking_id AND b.status <> 'cancelled'
   GROUP BY hb.room_type_id, n.night
),
peak AS (
  SELECT room_type_id, MAX(rooms_booked) AS max_booked
    FROM nightly
   GROUP BY room_type_id
)
SELECT h.hotel_id, h.name, h.address, h.star_rating, h.image_url,
       MIN(rt.price_per_night) AS price_from,
       SUM(rt.total_rooms - COALESCE(p.max_booked, 0)) AS rooms_left
  FROM hotels h
  JOIN room_types rt ON rt.hotel_id = h.hotel_id
  LEFT JOIN peak p   ON p.room_type_id = rt.room_type_id
 WHERE h.destination_id = :destination_id
   AND h.is_active = TRUE
   AND (:min_star IS NULL OR h.star_rating >= :min_star)
   AND rt.capacity * :rooms >= :guests
   AND rt.total_rooms - COALESCE(p.max_booked, 0) >= :rooms
 GROUP BY h.hotel_id, h.name, h.address, h.star_rating, h.image_url
 ORDER BY price_from, h.hotel_id
""")


async def search_hotels(
    db: AsyncSession,
    destination_id: int,
    check_in: date,
    check_out: date,
    rooms: int,
    guests: int,
    min_star: int | None,
):
    check_stay(check_in, check_out)
    params = {
        "destination_id": destination_id,
        "check_in": check_in,
        "check_out": check_out,
        "rooms": rooms,
        "guests": guests,
        "min_star": min_star,  # None 会变成 SQL 的 NULL
    }
    return (await db.execute(HOTEL_SEARCH_SQL, params)).all()


async def get_hotel(db: AsyncSession, hotel_id: int):
    """酒店详情，带上所在城市和国家。停用的酒店当成不存在。"""
    stmt = (
        select(
            Hotel.hotel_id, Hotel.destination_id, Destination.city, Destination.country,
            Hotel.name, Hotel.address, Hotel.star_rating, Hotel.description, Hotel.image_url,
        )
        # hotels 到 destinations 只有一个外键，SQLAlchemy 能自己推断出 ON 条件
        .join(Destination)
        .where(Hotel.hotel_id == hotel_id, Hotel.is_active.is_(True))
    )
    hotel = (await db.execute(stmt)).first()
    if hotel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hotel not found")
    return hotel


# 报告 Q3：一家酒店每种房型在这几晚还剩几间。和 report_queries.sql 的区别：多取 total_rooms。
# 剩余为 0 的房型也返回（前端灰掉），所以没有「剩余 >= 间数」的条件。
HOTEL_ROOMS_SQL = text("""
WITH RECURSIVE nights AS (
  SELECT CAST(:check_in AS DATE) AS night
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < :check_out
),
nightly AS (
  SELECT hb.room_type_id, n.night, SUM(hb.num_rooms) AS rooms_booked
    FROM nights n
    JOIN hotel_bookings hb ON hb.check_in <= n.night AND hb.check_out > n.night
    JOIN bookings b        ON b.booking_id = hb.booking_id AND b.status <> 'cancelled'
   GROUP BY hb.room_type_id, n.night
)
SELECT rt.room_type_id, rt.name, rt.capacity, rt.price_per_night, rt.total_rooms,
       rt.total_rooms - COALESCE(MAX(nl.rooms_booked), 0) AS rooms_left
  FROM room_types rt
  LEFT JOIN nightly nl ON nl.room_type_id = rt.room_type_id
 WHERE rt.hotel_id = :hotel_id
 GROUP BY rt.room_type_id, rt.name, rt.capacity, rt.price_per_night, rt.total_rooms
 ORDER BY rt.price_per_night, rt.room_type_id
""")


async def hotel_rooms(db: AsyncSession, hotel_id: int, check_in: date, check_out: date):
    check_stay(check_in, check_out)
    # 先确认酒店存在且启用：不存在时返回 404，而不是一个让人误会的空列表
    await get_hotel(db, hotel_id)
    params = {"hotel_id": hotel_id, "check_in": check_in, "check_out": check_out}
    return (await db.execute(HOTEL_ROOMS_SQL, params)).all()


# =====================================================================
# 套餐（报告 Q4、Q5）和评价
# =====================================================================

def package_card_query():
    """套餐卡片共用的查询：视图 v_package_stats 提供评分和销量，description 视图里没有，从套餐表取。

    只取启用中的套餐。返回的是查询本身，调用方再往上加筛选、排序、分页。
    """
    return (
        select(
            PackageStats.package_id,
            PackageStats.title,
            TourPackage.description,
            PackageStats.city,
            PackageStats.country,
            PackageStats.duration_days,
            PackageStats.base_price,
            PackageStats.image_url,
            PackageStats.avg_rating,
            PackageStats.review_count,
            PackageStats.people_sold,
        )
        # 视图没有声明外键，SQLAlchemy 推断不出怎么连，ON 条件要自己写
        .join(TourPackage, TourPackage.package_id == PackageStats.package_id)
        .where(PackageStats.is_active.is_(True))
    )


# 三种排序方式。最后都加上 package_id：分页时如果两条记录排序值一样，
# 不加的话 MySQL 每次返回的先后顺序可能不同，翻页时同一个套餐可能出现两次或被跳过
PACKAGE_SORTS = {
    "rating": (PackageStats.avg_rating.desc(), PackageStats.people_sold.desc()),  # 评分高的在前，同分看销量
    "price": (PackageStats.base_price.asc(),),                                      # 便宜的在前
    "sales": (PackageStats.people_sold.desc(),),                                    # 卖得多的在前
}


async def list_packages(
    db: AsyncSession,
    destination_id: int | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
    min_days: int | None,
    max_days: int | None,
    sort: str,
    page: int,
    size: int,
) -> dict:
    """套餐列表（报告 Q4），所有筛选条件都是可选的。"""
    stmt = package_card_query()
    if destination_id is not None:
        stmt = stmt.where(PackageStats.destination_id == destination_id)
    if min_price is not None:
        stmt = stmt.where(PackageStats.base_price >= min_price)
    if max_price is not None:
        stmt = stmt.where(PackageStats.base_price <= max_price)
    if min_days is not None:
        stmt = stmt.where(PackageStats.duration_days >= min_days)
    if max_days is not None:
        stmt = stmt.where(PackageStats.duration_days <= max_days)

    # *PACKAGE_SORTS[sort]：把元组拆开当成多个参数传进去，等于 order_by(条件1, 条件2, package_id)
    stmt = stmt.order_by(*PACKAGE_SORTS[sort], PackageStats.package_id)
    return await paginate(db, stmt, page, size)


async def featured_packages(db: AsyncSession, limit: int):
    """首页推荐：评分最高的几个，同分时销量高的在前。"""
    stmt = package_card_query().order_by(*PACKAGE_SORTS["rating"], PackageStats.package_id).limit(limit)
    return (await db.execute(stmt)).all()


async def get_package(db: AsyncSession, package_id: int) -> dict:
    """套餐详情 + 今天以后出发的各期（报告 Q5）。"""
    stmt = (
        select(
            PackageStats.package_id, PackageStats.title, TourPackage.description, TourPackage.itinerary,
            PackageStats.duration_days, PackageStats.base_price, PackageStats.image_url,
            PackageStats.destination_id, PackageStats.city, PackageStats.country,
            PackageStats.avg_rating, PackageStats.review_count, PackageStats.people_sold,
        )
        .join(TourPackage, TourPackage.package_id == PackageStats.package_id)
        .where(PackageStats.package_id == package_id, PackageStats.is_active.is_(True))
    )
    package = (await db.execute(stmt)).first()
    if package is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package not found")

    # 评分分布：每个星级各有几条评价，详情页评价区顶部画成 5 根横条。
    # SELECT rating, COUNT(*) FROM reviews WHERE package_id = ? GROUP BY rating
    # GROUP BY 只返回「有人打过」的星级，例如只有 5 星和 4 星时只有两行；
    # 所以先把结果变成 {星级: 条数} 的字典，再按 5 到 1 逐个取，没人打的星级补 0，前端总能拿到完整的 5 项
    counted = dict((await db.execute(
        select(Review.rating, func.count()).where(Review.package_id == package_id).group_by(Review.rating)
    )).all())
    # range(5, 0, -1)：从 5 开始、每次减 1、到 0 之前停，即 5, 4, 3, 2, 1
    rating_counts = [{"rating": star, "count": counted.get(star, 0)} for star in range(5, 0, -1)]

    # Q5：已经出发的不显示，也订不了。func.curdate() 生成 SQL 的 CURDATE()，即今天的日期。
    # 名额为 0 的期也返回，前端显示「已满」
    schedules = (await db.scalars(
        select(PackageSchedule)
        .where(PackageSchedule.package_id == package_id, PackageSchedule.start_date > func.curdate())
        .order_by(PackageSchedule.start_date)
    )).all()

    # 行的 ._mapping 是「列名 → 值」的字典视图；转成 dict 后再加上评分分布和 schedules，交给 PackageDetailOut
    return {**package._mapping, "rating_counts": rating_counts, "schedules": schedules}


async def package_reviews(db: AsyncSession, package_id: int, page: int, size: int) -> dict:
    """某个套餐的评价，新的在前，分页。评价人只给出姓名。"""
    stmt = (
        select(Review.review_id, User.full_name, Review.rating, Review.comment, Review.created_at)
        .join(User, User.user_id == Review.user_id)
        .where(Review.package_id == package_id)
        .order_by(Review.created_at.desc(), Review.review_id.desc())
    )
    return await paginate(db, stmt, page, size)
