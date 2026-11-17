# =====================================================================
# services/report_service.py —— 后台 Dashboard 和报表
#
# 每个函数执行 database/report_queries.sql 里对应的那条查询（Q12–Q19），用 text() 写原 SQL，
# 和报告附录保持同一份。和报告里不同的地方，都在每条 SQL 上面注明了，主要是三类：
#   1. 报告里的 @变量 换成 :参数，由代码传进来；
#   2. 多取了编号列（package_id、flight_id……），前端点击一行要跳到详情页；
#   3. 加了 LIMIT 或第二排序键，让结果条数可控、顺序稳定。
#
# SQL 里的 % 号（DATE_FORMAT 的 '%Y-%m'）在 text() 里照写就行，SQLAlchemy 会自己处理，
# 不会和参数的写法弄混。
# =====================================================================

from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import catalog_service


# =====================================================================
# 月份小工具：报表的月份参数是 "2026-07" 这样的字符串
# =====================================================================

def parse_month(month: str) -> date:
    """"2026-07" → date(2026, 7, 1)，即这个月的 1 号。格式已经在路由里用正则检查过。"""
    return date(int(month[:4]), int(month[5:7]), 1)


def add_months(first_day: date, n: int) -> date:
    """某月 1 号往后（n 为负数就是往前）数 n 个月，返回那个月的 1 号。

    把「年、月」换算成「从公元 0 年起的第几个月」再加减，就不用自己处理跨年：
    2026 年 11 月 + 3 个月 → 第 2026*12+10+3 个月 → divmod 除以 12 → 2027 年 1 月。
    """
    index = first_day.year * 12 + (first_day.month - 1) + n
    year, month0 = divmod(index, 12)  # divmod(a, b) 同时得到商和余数
    return date(year, month0 + 1, 1)


def month_list(start: date, end: date) -> list[str]:
    """从 start 所在的月到 end 所在的月（包括两头），每月一个 "YYYY-MM"。"""
    months = []
    current = start
    while current <= end:
        months.append(f"{current:%Y-%m}")
        current = add_months(current, 1)
    return months


# =====================================================================
# Q12 按产品类型的月收入（报表页、Dashboard 折线图）
# =====================================================================

# 和报告一样：视图 v_monthly_revenue 每月每种产品一行，CASE WHEN 把它转成每月一行、三种产品各一列
MONTHLY_REVENUE_SQL = text("""
SELECT month,
       SUM(CASE WHEN item_type = 'flight'  THEN revenue ELSE 0 END) AS flights,
       SUM(CASE WHEN item_type = 'hotel'   THEN revenue ELSE 0 END) AS hotels,
       SUM(CASE WHEN item_type = 'package' THEN revenue ELSE 0 END) AS packages,
       SUM(revenue) AS total
  FROM v_monthly_revenue
 WHERE month BETWEEN :month_from AND :month_to
 GROUP BY month
 ORDER BY month
""")


async def monthly_revenue(db: AsyncSession, month_from: str, month_to: str) -> list[dict]:
    """每月一行，没有收入的月份补 0。

    SQL 只会返回有订单的月份。如果直接把结果给图表，没收入的月份会从横轴上消失，
    折线从 3 月直接连到 5 月，看起来像 4 月也有收入。所以先列出范围内的每个月，再把查到的数填进去。
    """
    start, end = parse_month(month_from), parse_month(month_to)
    if start > end:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The start month cannot be after the end month")
    months = month_list(start, end)
    if len(months) > 60:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please choose at most 60 months")

    rows = (await db.execute(MONTHLY_REVENUE_SQL, {"month_from": month_from, "month_to": month_to})).all()
    # {"2026-07": 那一行（转成字典）, ...}，下面按月份查找。dict(row._mapping)：查询结果的一行 → 普通字典
    found = {row.month: dict(row._mapping) for row in rows}
    zero = Decimal(0)
    return [found.get(m) or {"month": m, "flights": zero, "hotels": zero, "packages": zero, "total": zero}
            for m in months]


# =====================================================================
# Dashboard：Q17 卡片 + 近 12 个月收入（Q12）+ 收入构成 + 最新 5 单 + Q18 低库存
# =====================================================================

# Q17，和报告完全一样。「今日」「本月」都写了上限（< 明天、< 下月 1 号）：
# 种子数据里有几个下单时间在未来的订单（为了 12 月演示时它们已成为过去），
# 只写下限 >= 今天的话，今天的卡片会把它们也算进去。
CARDS_SQL = text("""
SELECT (SELECT COUNT(*) FROM bookings
         WHERE created_at >= CURDATE() AND created_at < CURDATE() + INTERVAL 1 DAY) AS bookings_today,
       (SELECT COALESCE(SUM(total_amount), 0) FROM bookings
         WHERE status IN ('confirmed', 'completed')
           AND created_at >= DATE_FORMAT(CURDATE(), '%Y-%m-01')
           AND created_at <  DATE_FORMAT(CURDATE(), '%Y-%m-01') + INTERVAL 1 MONTH) AS revenue_this_month,
       (SELECT COUNT(*) FROM users WHERE role = 'customer') AS customers,
       (SELECT COUNT(*) FROM bookings WHERE status = 'pending') AS pending_bookings
""")

# 最新 5 单：订单接上客户姓名，按下单时间倒序
LATEST_BOOKINGS_SQL = text("""
SELECT b.booking_id, b.booking_code, u.full_name AS customer_name, b.status, b.total_amount, b.created_at
  FROM bookings b
  JOIN users u ON u.user_id = b.user_id
 ORDER BY b.created_at DESC, b.booking_id DESC
 LIMIT 5
""")

# Q18。和报告相比多了 ref_id 一列（航班编号 / 套餐编号），前端点一行要跳到对应的管理页；
# 排序多加 item，剩余数相同时顺序固定。UNION ALL 上下两段的列要一一对应：类型、编号、名称、剩余数
LOW_STOCK_SQL = text("""
SELECT 'flight' AS kind, f.flight_id AS ref_id,
       CONCAT(f.flight_no, ' ', DATE_FORMAT(f.depart_time, '%Y-%m-%d')) AS item,
       f.available_seats AS left_count
  FROM flights f
 WHERE f.depart_time > NOW() AND f.is_active = TRUE AND f.available_seats < 5
UNION ALL
SELECT 'package', p.package_id, CONCAT(p.title, ' ', s.start_date), s.available_slots
  FROM package_schedules s
  JOIN tour_packages p ON p.package_id = s.package_id
 WHERE s.start_date > CURDATE() AND p.is_active = TRUE AND s.available_slots < 3
 ORDER BY left_count, item
""")


async def dashboard(db: AsyncSession) -> dict:
    cards = (await db.execute(CARDS_SQL)).one()

    # 近 12 个月：本月加上前 11 个月
    this_month = date.today().replace(day=1)  # 本月 1 号
    first_month = add_months(this_month, -11)
    revenue = await monthly_revenue(db, f"{first_month:%Y-%m}", f"{this_month:%Y-%m}")

    # 收入构成：把这 12 个月每种产品的收入加起来。sum(生成器)：把每个月的数依次相加
    mix = {kind: sum(row[kind] for row in revenue) for kind in ("flights", "hotels", "packages")}

    return {
        "cards": cards,
        "monthly_revenue": revenue,
        "revenue_mix": mix,
        "latest_bookings": (await db.execute(LATEST_BOOKINGS_SQL)).all(),
        "low_stock": (await db.execute(LOW_STOCK_SQL)).all(),
    }


# =====================================================================
# Q13 畅销套餐
# =====================================================================

# 和报告相比：多取 package_id；LIMIT 由参数决定；排序多加 package_id 保证顺序稳定
TOP_PACKAGES_SQL = text("""
SELECT package_id, title, city, people_sold, revenue, avg_rating
  FROM v_package_stats
 ORDER BY people_sold DESC, revenue DESC, package_id
 LIMIT :limit
""")


async def top_packages(db: AsyncSession, limit: int) -> list:
    return (await db.execute(TOP_PACKAGES_SQL, {"limit": limit})).all()


# =====================================================================
# Q14 热门目的地：前台首页已经有同一条查询（catalog_service.POPULAR_DESTINATIONS_SQL），直接复用。
# 它比报表多返回介绍和图片两列，响应模型 TopDestinationRow 里没列，会被自动丢掉。
# 订单数相同时按城市名排（报告里的 Q14 也是），LIMIT 截出来的城市才固定。
# =====================================================================

async def top_destinations(db: AsyncSession, limit: int) -> list:
    return await catalog_service.popular_destinations(db, limit)


# =====================================================================
# Q15 航班满座率
# =====================================================================

# 和报告相比：多取 flight_id；满座率相同时按起飞时间排
FLIGHT_LOAD_SQL = text("""
SELECT flight_id, flight_no, origin, destination, depart_time, total_seats, seats_sold, load_factor_pct
  FROM v_flight_load
 WHERE depart_time BETWEEN :date_from AND :date_to
 ORDER BY load_factor_pct DESC, depart_time
""")


async def flight_load(db: AsyncSession, date_from: datetime, date_to: datetime) -> list:
    if date_from > date_to:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "date_from cannot be after date_to")
    return (await db.execute(FLIGHT_LOAD_SQL, {"date_from": date_from, "date_to": date_to})).all()


# =====================================================================
# Q16 酒店月入住率
# =====================================================================

# 和报告相比：多取 hotel_id；@month_start、@month_end 换成参数，由 Python 算好传进来；
# 入住率相同时按酒店编号排。同一个 :参数 在 SQL 里出现几次都可以，传一次就行
HOTEL_OCCUPANCY_SQL = text("""
SELECT h.hotel_id, h.name,
       cap.room_nights AS room_nights_available,
       COALESCE(sold.room_nights, 0) AS room_nights_sold,
       ROUND(COALESCE(sold.room_nights, 0) * 100 / cap.room_nights, 1) AS occupancy_pct
  FROM hotels h
  JOIN (SELECT hotel_id, SUM(total_rooms) * DATEDIFF(:month_end, :month_start) AS room_nights
          FROM room_types GROUP BY hotel_id) cap ON cap.hotel_id = h.hotel_id
  LEFT JOIN (SELECT rt.hotel_id,
                    SUM(hb.num_rooms * DATEDIFF(LEAST(hb.check_out, :month_end),
                                                GREATEST(hb.check_in, :month_start))) AS room_nights
               FROM hotel_bookings hb
               JOIN room_types rt ON rt.room_type_id = hb.room_type_id
               JOIN bookings b    ON b.booking_id = hb.booking_id AND b.status IN ('confirmed', 'completed')
              WHERE hb.check_in < :month_end AND hb.check_out > :month_start
              GROUP BY rt.hotel_id) sold ON sold.hotel_id = h.hotel_id
 ORDER BY occupancy_pct DESC, h.hotel_id
""")


async def hotel_occupancy(db: AsyncSession, month: str) -> list:
    month_start = parse_month(month)            # 本月 1 号
    month_end = add_months(month_start, 1)      # 下月 1 号（不含）
    return (await db.execute(HOTEL_OCCUPANCY_SQL, {"month_start": month_start, "month_end": month_end})).all()


# =====================================================================
# Q19 客户消费排行（窗口函数 RANK）
# =====================================================================

# 和报告相比：多取 user_id；报告里没有 ORDER BY，这里按名次排，再取前 :limit 名
TOP_CUSTOMERS_SQL = text("""
SELECT u.user_id, u.full_name, COUNT(*) AS bookings, SUM(b.total_amount) AS spent,
       RANK() OVER (ORDER BY SUM(b.total_amount) DESC) AS spend_rank
  FROM users u
  JOIN bookings b ON b.user_id = u.user_id
 WHERE b.status IN ('confirmed', 'completed')
 GROUP BY u.user_id, u.full_name
 ORDER BY spend_rank, u.user_id
 LIMIT :limit
""")


async def top_customers(db: AsyncSession, limit: int) -> list:
    return (await db.execute(TOP_CUSTOMERS_SQL, {"limit": limit})).all()
