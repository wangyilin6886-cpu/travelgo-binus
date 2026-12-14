
from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException, status

from app.core.database import Database
from app.services import catalog_service



def parse_month(month: str) -> date:
    return date(int(month[:4]), int(month[5:7]), 1)


def add_months(first_day: date, n: int) -> date:
    index = first_day.year * 12 + (first_day.month - 1) + n
    year, month0 = divmod(index, 12)
    return date(year, month0 + 1, 1)


def month_list(start: date, end: date) -> list[str]:
    months = []
    current = start
    while current <= end:
        months.append(f"{current:%Y-%m}")
        current = add_months(current, 1)
    return months



MONTHLY_REVENUE_SQL = """
SELECT month,
       SUM(CASE WHEN item_type = 'flight'  THEN revenue ELSE 0 END) AS flights,
       SUM(CASE WHEN item_type = 'hotel'   THEN revenue ELSE 0 END) AS hotels,
       SUM(CASE WHEN item_type = 'package' THEN revenue ELSE 0 END) AS packages,
       SUM(revenue) AS total
  FROM v_monthly_revenue
 WHERE month BETWEEN %(month_from)s AND %(month_to)s
 GROUP BY month
 ORDER BY month
"""


async def monthly_revenue(db: Database, month_from: str, month_to: str) -> list[dict]:
    start, end = parse_month(month_from), parse_month(month_to)
    if start > end:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The start month cannot be after the end month")
    months = month_list(start, end)
    if len(months) > 60:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please choose at most 60 months")

    rows = await db.fetch_all(MONTHLY_REVENUE_SQL, {"month_from": month_from, "month_to": month_to})
    found = {row["month"]: row for row in rows}
    zero = Decimal(0)
    return [found.get(m) or {"month": m, "flights": zero, "hotels": zero, "packages": zero, "total": zero}
            for m in months]



CARDS_SQL = """
SELECT (SELECT COUNT(*) FROM bookings
         WHERE created_at >= CURDATE() AND created_at < CURDATE() + INTERVAL 1 DAY) AS bookings_today,
       (SELECT COALESCE(SUM(total_amount), 0) FROM bookings
         WHERE status IN ('confirmed', 'completed')
           AND created_at >= DATE_FORMAT(CURDATE(), '%Y-%m-01')
           AND created_at <  DATE_FORMAT(CURDATE(), '%Y-%m-01') + INTERVAL 1 MONTH) AS revenue_this_month,
       (SELECT COUNT(*) FROM users WHERE role = 'customer') AS customers,
       (SELECT COUNT(*) FROM bookings WHERE status = 'pending') AS pending_bookings
"""

LATEST_BOOKINGS_SQL = """
SELECT b.booking_id, b.booking_code, u.full_name AS customer_name, b.status, b.total_amount, b.created_at
  FROM bookings b
  JOIN users u ON u.user_id = b.user_id
 ORDER BY b.created_at DESC, b.booking_id DESC
 LIMIT 5
"""

LOW_STOCK_SQL = """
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
"""


async def dashboard(db: Database) -> dict:
    cards = await db.fetch_one(CARDS_SQL)

    this_month = date.today().replace(day=1)
    first_month = add_months(this_month, -11)
    revenue = await monthly_revenue(db, f"{first_month:%Y-%m}", f"{this_month:%Y-%m}")

    mix = {kind: sum(row[kind] for row in revenue) for kind in ("flights", "hotels", "packages")}

    return {
        "cards": cards,
        "monthly_revenue": revenue,
        "revenue_mix": mix,
        "latest_bookings": await db.fetch_all(LATEST_BOOKINGS_SQL),
        "low_stock": await db.fetch_all(LOW_STOCK_SQL),
    }



TOP_PACKAGES_SQL = """
SELECT package_id, title, city, people_sold, revenue, avg_rating
  FROM v_package_stats
 ORDER BY people_sold DESC, revenue DESC, package_id
 LIMIT %(limit)s
"""


async def top_packages(db: Database, limit: int) -> list[dict]:
    return await db.fetch_all(TOP_PACKAGES_SQL, {"limit": limit})



async def top_destinations(db: Database, limit: int) -> list[dict]:
    return await catalog_service.popular_destinations(db, limit)



FLIGHT_LOAD_SQL = """
SELECT flight_id, flight_no, origin, destination, depart_time, total_seats, seats_sold, load_factor_pct
  FROM v_flight_load
 WHERE depart_time BETWEEN %(date_from)s AND %(date_to)s
 ORDER BY load_factor_pct DESC, depart_time
"""


async def flight_load(db: Database, date_from: datetime, date_to: datetime) -> list[dict]:
    if date_from > date_to:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "date_from cannot be after date_to")
    return await db.fetch_all(FLIGHT_LOAD_SQL, {"date_from": date_from, "date_to": date_to})



HOTEL_OCCUPANCY_SQL = """
SELECT h.hotel_id, h.name,
       cap.room_nights AS room_nights_available,
       COALESCE(sold.room_nights, 0) AS room_nights_sold,
       ROUND(COALESCE(sold.room_nights, 0) * 100 / cap.room_nights, 1) AS occupancy_pct
  FROM hotels h
  JOIN (SELECT hotel_id, SUM(total_rooms) * DATEDIFF(%(month_end)s, %(month_start)s) AS room_nights
          FROM room_types GROUP BY hotel_id) cap ON cap.hotel_id = h.hotel_id
  LEFT JOIN (SELECT rt.hotel_id,
                    SUM(hb.num_rooms * DATEDIFF(LEAST(hb.check_out, %(month_end)s),
                                                GREATEST(hb.check_in, %(month_start)s))) AS room_nights
               FROM hotel_bookings hb
               JOIN room_types rt ON rt.room_type_id = hb.room_type_id
               JOIN bookings b    ON b.booking_id = hb.booking_id AND b.status IN ('confirmed', 'completed')
              WHERE hb.check_in < %(month_end)s AND hb.check_out > %(month_start)s
              GROUP BY rt.hotel_id) sold ON sold.hotel_id = h.hotel_id
 ORDER BY occupancy_pct DESC, h.hotel_id
"""


async def hotel_occupancy(db: Database, month: str) -> list[dict]:
    month_start = parse_month(month)
    month_end = add_months(month_start, 1)
    return await db.fetch_all(HOTEL_OCCUPANCY_SQL, {"month_start": month_start, "month_end": month_end})



TOP_CUSTOMERS_SQL = """
SELECT u.user_id, u.full_name, COUNT(*) AS bookings, SUM(b.total_amount) AS spent,
       RANK() OVER (ORDER BY SUM(b.total_amount) DESC) AS spend_rank
  FROM users u
  JOIN bookings b ON b.user_id = u.user_id
 WHERE b.status IN ('confirmed', 'completed')
 GROUP BY u.user_id, u.full_name
 ORDER BY spend_rank, u.user_id
 LIMIT %(limit)s
"""


async def top_customers(db: Database, limit: int) -> list[dict]:
    return await db.fetch_all(TOP_CUSTOMERS_SQL, {"limit": limit})
