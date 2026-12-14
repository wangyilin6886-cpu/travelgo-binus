
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from fastapi import HTTPException, status

from app.core.database import Database
from app.core.pagination import paginate

MAX_NIGHTS = 30



async def list_destinations(db: Database) -> list[dict]:
    return await db.fetch_all("""
        SELECT destination_id, city, country, airport_code, description, image_url
          FROM destinations
         ORDER BY city
    """)


POPULAR_DESTINATIONS_SQL = """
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
 LIMIT %(limit)s
"""


async def popular_destinations(db: Database, limit: int) -> list[dict]:
    return await db.fetch_all(POPULAR_DESTINATIONS_SQL, {"limit": limit})


async def list_airlines(db: Database) -> list[dict]:
    return await db.fetch_all("SELECT airline_id, name, code FROM airlines ORDER BY name")



FLIGHT_SELECT = """
SELECT f.flight_id, a.name AS airline, a.code AS airline_code, f.flight_no,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.arrive_time, f.price, f.available_seats
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id
"""

FLIGHT_SORTS = {
    "price": "f.price, f.depart_time",
    "depart": "f.depart_time, f.price",
}


async def search_flights(
    db: Database,
    origin_id: int,
    dest_id: int,
    day: date,
    passengers: int,
    airline_ids: list[int] | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
    sort: str,
) -> list[dict]:
    day_start = datetime.combine(day, time.min)
    day_end = day_start + timedelta(days=1)

    where = [
        "f.origin_id = %(origin_id)s",
        "f.dest_id = %(dest_id)s",
        "f.depart_time >= %(day_start)s",
        "f.depart_time < %(day_end)s",
        "f.depart_time > NOW()",
        "f.is_active = TRUE",
        "f.available_seats >= %(passengers)s",
    ]
    params = {
        "origin_id": origin_id, "dest_id": dest_id, "day_start": day_start, "day_end": day_end,
        "passengers": passengers, "min_price": min_price, "max_price": max_price,
    }

    if airline_ids:
        where.append("f.airline_id IN %(airline_ids)s")
        params["airline_ids"] = tuple(airline_ids)
    if min_price is not None:
        where.append("f.price >= %(min_price)s")
    if max_price is not None:
        where.append("f.price <= %(max_price)s")

    sql = f"{FLIGHT_SELECT} WHERE {' AND '.join(where)} ORDER BY {FLIGHT_SORTS[sort]}"
    return await db.fetch_all(sql, params)


async def get_flight(db: Database, flight_id: int) -> dict:
    flight = await db.fetch_one(f"{FLIGHT_SELECT} WHERE f.flight_id = %(flight_id)s AND f.is_active = TRUE",
                                {"flight_id": flight_id})
    if flight is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Flight not found")
    return flight



CALENDAR_DAYS = 7

FLIGHT_CALENDAR_SQL = """
SELECT DATE(f.depart_time) AS day, MIN(f.price) AS min_price, COUNT(*) AS flights
  FROM flights f
 WHERE f.origin_id = %(origin_id)s
   AND f.dest_id = %(dest_id)s
   AND f.depart_time >= %(start)s
   AND f.depart_time < %(end)s
   AND f.depart_time > NOW()
   AND f.is_active = TRUE
   AND f.available_seats >= %(passengers)s
 GROUP BY DATE(f.depart_time)
 ORDER BY day
"""


async def flight_calendar(db: Database, origin_id: int, dest_id: int, day: date, passengers: int) -> list[dict]:
    start = max(day - timedelta(days=3), date.today())
    end = start + timedelta(days=CALENDAR_DAYS)
    params = {
        "origin_id": origin_id,
        "dest_id": dest_id,
        "passengers": passengers,
        "start": datetime.combine(start, time.min),
        "end": datetime.combine(end, time.min),
    }
    rows = await db.fetch_all(FLIGHT_CALENDAR_SQL, params)

    found = {row["day"]: row for row in rows}
    days = []
    for i in range(CALENDAR_DAYS):
        current = start + timedelta(days=i)
        row = found.get(current)
        days.append({
            "day": current,
            "min_price": row["min_price"] if row else None,
            "flights": row["flights"] if row else 0,
        })
    return days


FLIGHT_DEALS_SQL = """
SELECT x.flight_id, x.dest_id AS destination_id, d.city, d.country, d.airport_code, d.image_url,
       x.price, x.depart_time
  FROM (
        SELECT f.flight_id, f.dest_id, f.price, f.depart_time,
               ROW_NUMBER() OVER (PARTITION BY f.dest_id ORDER BY f.price, f.depart_time) AS rn
          FROM flights f
         WHERE f.origin_id = %(origin_id)s
           AND f.depart_time > NOW()
           AND f.is_active = TRUE
           AND f.available_seats > 0
       ) x
  JOIN destinations d ON d.destination_id = x.dest_id
 WHERE x.rn = 1
 ORDER BY x.price, d.city
 LIMIT %(limit)s
"""


async def flight_deals(db: Database, origin_id: int, limit: int) -> list[dict]:
    return await db.fetch_all(FLIGHT_DEALS_SQL, {"origin_id": origin_id, "limit": limit})



def check_stay(check_in: date, check_out: date) -> None:
    if check_in < date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Check-in date is in the past")
    nights = (check_out - check_in).days
    if not 1 <= nights <= MAX_NIGHTS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"A hotel stay must be 1 to {MAX_NIGHTS} nights")


HOTEL_SEARCH_SQL = """
WITH RECURSIVE nights AS (
  SELECT CAST(%(check_in)s AS DATE) AS night
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < %(check_out)s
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
 WHERE h.destination_id = %(destination_id)s
   AND h.is_active = TRUE
   AND (%(min_star)s IS NULL OR h.star_rating >= %(min_star)s)
   AND rt.capacity * %(rooms)s >= %(guests)s
   AND rt.total_rooms - COALESCE(p.max_booked, 0) >= %(rooms)s
 GROUP BY h.hotel_id, h.name, h.address, h.star_rating, h.image_url
 ORDER BY price_from, h.hotel_id
"""


async def search_hotels(
    db: Database,
    destination_id: int,
    check_in: date,
    check_out: date,
    rooms: int,
    guests: int,
    min_star: int | None,
) -> list[dict]:
    check_stay(check_in, check_out)
    params = {
        "destination_id": destination_id,
        "check_in": check_in,
        "check_out": check_out,
        "rooms": rooms,
        "guests": guests,
        "min_star": min_star,
    }
    return await db.fetch_all(HOTEL_SEARCH_SQL, params)


HOTEL_SQL = """
SELECT h.hotel_id, h.destination_id, d.city, d.country,
       h.name, h.address, h.star_rating, h.description, h.image_url
  FROM hotels h
  JOIN destinations d ON d.destination_id = h.destination_id
 WHERE h.hotel_id = %(hotel_id)s AND h.is_active = TRUE
"""


async def get_hotel(db: Database, hotel_id: int) -> dict:
    hotel = await db.fetch_one(HOTEL_SQL, {"hotel_id": hotel_id})
    if hotel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hotel not found")
    return hotel


HOTEL_ROOMS_SQL = """
WITH RECURSIVE nights AS (
  SELECT CAST(%(check_in)s AS DATE) AS night
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < %(check_out)s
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
 WHERE rt.hotel_id = %(hotel_id)s
 GROUP BY rt.room_type_id, rt.name, rt.capacity, rt.price_per_night, rt.total_rooms
 ORDER BY rt.price_per_night, rt.room_type_id
"""


async def hotel_rooms(db: Database, hotel_id: int, check_in: date, check_out: date) -> list[dict]:
    check_stay(check_in, check_out)
    await get_hotel(db, hotel_id)
    params = {"hotel_id": hotel_id, "check_in": check_in, "check_out": check_out}
    return await db.fetch_all(HOTEL_ROOMS_SQL, params)



PACKAGE_CARD_SELECT = """
SELECT v.package_id, v.title, p.description, v.city, v.country, v.duration_days, v.base_price,
       v.image_url, v.avg_rating, v.review_count, v.people_sold
  FROM v_package_stats v
  JOIN tour_packages p ON p.package_id = v.package_id
"""

PACKAGE_SORTS = {
    "rating": "v.avg_rating DESC, v.people_sold DESC",
    "price": "v.base_price",
    "sales": "v.people_sold DESC",
}


async def list_packages(
    db: Database,
    destination_id: int | None,
    min_price: Decimal | None,
    max_price: Decimal | None,
    min_days: int | None,
    max_days: int | None,
    sort: str,
    page: int,
    size: int,
) -> dict:
    where = ["v.is_active = TRUE"]
    if destination_id is not None:
        where.append("v.destination_id = %(destination_id)s")
    if min_price is not None:
        where.append("v.base_price >= %(min_price)s")
    if max_price is not None:
        where.append("v.base_price <= %(max_price)s")
    if min_days is not None:
        where.append("v.duration_days >= %(min_days)s")
    if max_days is not None:
        where.append("v.duration_days <= %(max_days)s")
    params = {"destination_id": destination_id, "min_price": min_price, "max_price": max_price,
              "min_days": min_days, "max_days": max_days}

    sql = f"{PACKAGE_CARD_SELECT} WHERE {' AND '.join(where)} ORDER BY {PACKAGE_SORTS[sort]}, v.package_id"
    return await paginate(db, sql, params, page, size)


async def featured_packages(db: Database, limit: int) -> list[dict]:
    sql = (f"{PACKAGE_CARD_SELECT} WHERE v.is_active = TRUE "
           f"ORDER BY {PACKAGE_SORTS['rating']}, v.package_id LIMIT %(limit)s")
    return await db.fetch_all(sql, {"limit": limit})


PACKAGE_SQL = """
SELECT v.package_id, v.title, p.description, p.itinerary, v.duration_days, v.base_price, v.image_url,
       v.destination_id, v.city, v.country, v.avg_rating, v.review_count, v.people_sold
  FROM v_package_stats v
  JOIN tour_packages p ON p.package_id = v.package_id
 WHERE v.package_id = %(package_id)s AND v.is_active = TRUE
"""

RATING_COUNTS_SQL = """
SELECT rating, COUNT(*) AS n
  FROM reviews
 WHERE package_id = %(package_id)s
 GROUP BY rating
"""

SCHEDULES_SQL = """
SELECT schedule_id, start_date, end_date, total_slots, available_slots
  FROM package_schedules
 WHERE package_id = %(package_id)s AND start_date > CURDATE()
 ORDER BY start_date
"""


async def get_package(db: Database, package_id: int) -> dict:
    params = {"package_id": package_id}
    package = await db.fetch_one(PACKAGE_SQL, params)
    if package is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package not found")

    counted = {row["rating"]: row["n"] for row in await db.fetch_all(RATING_COUNTS_SQL, params)}
    rating_counts = [{"rating": star, "count": counted.get(star, 0)} for star in range(5, 0, -1)]

    schedules = await db.fetch_all(SCHEDULES_SQL, params)

    return {**package, "rating_counts": rating_counts, "schedules": schedules}


PACKAGE_REVIEWS_SQL = """
SELECT r.review_id, u.full_name, r.rating, r.comment, r.created_at
  FROM reviews r
  JOIN users u ON u.user_id = r.user_id
 WHERE r.package_id = %(package_id)s
 ORDER BY r.created_at DESC, r.review_id DESC
"""


async def package_reviews(db: Database, package_id: int, page: int, size: int) -> dict:
    return await paginate(db, PACKAGE_REVIEWS_SQL, {"package_id": package_id}, page, size)
