
import secrets
from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status

from app.core.database import Database
from app.schemas.booking import BookingCreate, PaymentCreate, ReviewCreate
from app.services.catalog_service import check_stay


def new_booking_code() -> str:
    return f"BK{date.today():%Y%m%d}{secrets.token_hex(3).upper()}"




TRAVELER_BY_PASSPORT_SQL = """
SELECT traveler_id, full_name, date_of_birth
  FROM travelers
 WHERE passport_no = %(passport_no)s
"""

FLIGHT_PRICE_SQL = "SELECT flight_id, price FROM flights WHERE flight_id = %(flight_id)s"

ROOM_TYPE_SQL = """
SELECT room_type_id, name, capacity, price_per_night
  FROM room_types
 WHERE room_type_id = %(room_type_id)s
"""

SCHEDULE_PRICE_SQL = """
SELECT s.schedule_id, p.base_price
  FROM package_schedules s
  JOIN tour_packages p ON p.package_id = s.package_id
 WHERE s.schedule_id = %(schedule_id)s
"""


INSERT_BOOKING_SQL = """
INSERT INTO bookings (booking_code, user_id, total_amount)
VALUES (%(booking_code)s, %(user_id)s, %(total_amount)s)
"""

INSERT_TRAVELER_SQL = """
INSERT INTO travelers (full_name, passport_no, date_of_birth)
VALUES (%(full_name)s, %(passport_no)s, %(date_of_birth)s)
"""

INSERT_BOOKING_TRAVELER_SQL = """
INSERT INTO booking_travelers (booking_id, traveler_id)
VALUES (%(booking_id)s, %(traveler_id)s)
"""

INSERT_FLIGHT_ITEM_SQL = """
INSERT INTO flight_bookings (booking_id, flight_id, num_passengers, subtotal)
VALUES (%(booking_id)s, %(flight_id)s, %(num_passengers)s, %(subtotal)s)
"""

INSERT_HOTEL_ITEM_SQL = """
INSERT INTO hotel_bookings (booking_id, room_type_id, check_in, check_out, num_rooms, subtotal)
VALUES (%(booking_id)s, %(room_type_id)s, %(check_in)s, %(check_out)s, %(num_rooms)s, %(subtotal)s)
"""

INSERT_PACKAGE_ITEM_SQL = """
INSERT INTO package_bookings (booking_id, schedule_id, num_people, subtotal)
VALUES (%(booking_id)s, %(schedule_id)s, %(num_people)s, %(subtotal)s)
"""

BOOKING_SQL = """
SELECT booking_id, booking_code, user_id, status, total_amount, created_at
  FROM bookings
 WHERE booking_id = %(booking_id)s
"""


async def create_booking(db: Database, user: dict, data: BookingCreate) -> dict:
    if not (data.flights or data.hotels or data.packages):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "A booking needs at least one flight, hotel or package")

    people = len(data.travelers)
    if len({t.passport_no for t in data.travelers}) != people:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Each traveler needs a different passport number")

    flight_ids = [i.flight_id for i in data.flights]
    if len(set(flight_ids)) != len(flight_ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The same flight is listed more than once")
    schedule_ids = [i.schedule_id for i in data.packages]
    if len(set(schedule_ids)) != len(schedule_ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The same departure is listed more than once")

    for item in data.hotels:
        check_stay(item.check_in, item.check_out)

    try:

        travelers = []
        for t in data.travelers:
            row = await db.fetch_one(TRAVELER_BY_PASSPORT_SQL, {"passport_no": t.passport_no})
            if row is not None and (row["full_name"].lower(), row["date_of_birth"]) != (t.full_name.lower(),
                                                                                        t.date_of_birth):
                raise HTTPException(status.HTTP_409_CONFLICT,
                                    f"Passport {t.passport_no} is registered with different details")
            travelers.append((row["traveler_id"] if row else None, t))

        total = Decimal("0")
        flight_items, hotel_items, package_items = [], [], []


        for item in sorted(data.flights, key=lambda i: i.flight_id):
            flight = await db.fetch_one(FLIGHT_PRICE_SQL, {"flight_id": item.flight_id})
            if flight is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"Flight {item.flight_id} not found")
            subtotal = flight["price"] * people
            flight_items.append({"flight_id": flight["flight_id"], "num_passengers": people, "subtotal": subtotal})
            total += subtotal

        for item in sorted(data.hotels, key=lambda i: (i.room_type_id, i.check_in)):
            room = await db.fetch_one(ROOM_TYPE_SQL, {"room_type_id": item.room_type_id})
            if room is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"Room type {item.room_type_id} not found")
            if room["capacity"] * item.num_rooms < people:
                raise HTTPException(status.HTTP_400_BAD_REQUEST,
                                    f"{item.num_rooms} {room['name']} room(s) cannot fit {people} travelers")
            nights = (item.check_out - item.check_in).days
            subtotal = room["price_per_night"] * nights * item.num_rooms
            hotel_items.append({"room_type_id": room["room_type_id"], "check_in": item.check_in,
                                "check_out": item.check_out, "num_rooms": item.num_rooms, "subtotal": subtotal})
            total += subtotal

        for item in sorted(data.packages, key=lambda i: i.schedule_id):
            row = await db.fetch_one(SCHEDULE_PRICE_SQL, {"schedule_id": item.schedule_id})
            if row is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, f"Departure {item.schedule_id} not found")
            subtotal = row["base_price"] * people
            package_items.append({"schedule_id": row["schedule_id"], "num_people": people, "subtotal": subtotal})
            total += subtotal

        booking_id = await db.insert(INSERT_BOOKING_SQL, {
            "booking_code": new_booking_code(), "user_id": user["user_id"], "total_amount": total})

        for traveler_id, t in travelers:
            if traveler_id is None:
                traveler_id = await db.insert(INSERT_TRAVELER_SQL, t.model_dump())
            await db.execute(INSERT_BOOKING_TRAVELER_SQL, {"booking_id": booking_id, "traveler_id": traveler_id})

        for item in flight_items:
            await db.execute(INSERT_FLIGHT_ITEM_SQL, {**item, "booking_id": booking_id})
        for item in hotel_items:
            await db.execute(INSERT_HOTEL_ITEM_SQL, {**item, "booking_id": booking_id})
        for item in package_items:
            await db.execute(INSERT_PACKAGE_ITEM_SQL, {**item, "booking_id": booking_id})

        await db.commit()
    except Exception:
        await db.rollback()
        raise

    return await db.fetch_one(BOOKING_SQL, {"booking_id": booking_id})



async def get_own_booking(db: Database, user: dict, booking_id: int) -> dict:
    booking = await db.fetch_one(BOOKING_SQL, {"booking_id": booking_id})
    if booking is None or booking["user_id"] != user["user_id"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return booking


INSERT_PAYMENT_SQL = """
INSERT INTO payments (booking_id, amount, method, status)
VALUES (%(booking_id)s, %(amount)s, %(method)s, %(status)s)
"""


async def pay_booking(db: Database, user: dict, booking_id: int, data: PaymentCreate) -> dict:
    booking = await get_own_booking(db, user, booking_id)
    await db.insert(INSERT_PAYMENT_SQL, {"booking_id": booking_id, "amount": booking["total_amount"],
                                         "method": data.method, "status": data.result})
    await db.commit()
    return await db.fetch_one(BOOKING_SQL, {"booking_id": booking_id})


async def cancel_booking(db: Database, user: dict, booking_id: int) -> None:
    await db.execute("CALL sp_cancel_booking(%(booking_id)s, %(user_id)s, %(is_admin)s)",
                     {"booking_id": booking_id, "user_id": user["user_id"], "is_admin": user["role"] == "admin"})
    await db.commit()



MY_BOOKINGS_SQL = """
SELECT b.booking_id, b.booking_code, b.created_at, b.status, b.total_amount,
       GROUP_CONCAT(DISTINCT i.item_type ORDER BY i.item_type) AS item_types,
       MIN(i.start_date) AS trip_start, MAX(i.end_date) AS trip_end,
       COUNT(DISTINCT bt.traveler_id) AS travelers
  FROM bookings b
  JOIN v_booking_items i    ON i.booking_id = b.booking_id
  JOIN booking_travelers bt ON bt.booking_id = b.booking_id
 WHERE b.user_id = %(user_id)s
   AND (%(status)s IS NULL OR b.status = %(status)s)
 GROUP BY b.booking_id
 ORDER BY b.created_at DESC, b.booking_id DESC
 LIMIT %(limit)s OFFSET %(offset)s
"""

MY_BOOKINGS_COUNT_SQL = """
SELECT COUNT(*) AS total
  FROM bookings b
 WHERE b.user_id = %(user_id)s
   AND (%(status)s IS NULL OR b.status = %(status)s)
"""


async def my_bookings(db: Database, user: dict, booking_status: str | None, page: int, size: int) -> dict:
    params = {"user_id": user["user_id"], "status": booking_status}
    total = await db.fetch_value(MY_BOOKINGS_COUNT_SQL, params)
    rows = await db.fetch_all(MY_BOOKINGS_SQL, {**params, "limit": size, "offset": (page - 1) * size})
    return {"items": rows, "total": total, "page": page, "size": size}



DETAIL_FLIGHTS_SQL = """
SELECT f.flight_id, f.flight_no, a.name AS airline,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.arrive_time, fb.num_passengers, fb.subtotal
  FROM flight_bookings fb
  JOIN flights f      ON f.flight_id = fb.flight_id
  JOIN airlines a     ON a.airline_id = f.airline_id
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id
 WHERE fb.booking_id = %(booking_id)s
 ORDER BY f.depart_time
"""

DETAIL_HOTELS_SQL = """
SELECT h.hotel_id, h.name AS hotel_name, rt.name AS room_type,
       hb.check_in, hb.check_out, hb.num_rooms, hb.subtotal
  FROM hotel_bookings hb
  JOIN room_types rt ON rt.room_type_id = hb.room_type_id
  JOIN hotels h      ON h.hotel_id = rt.hotel_id
 WHERE hb.booking_id = %(booking_id)s
 ORDER BY hb.check_in
"""

DETAIL_PACKAGES_SQL = """
SELECT s.schedule_id, p.package_id, p.title, s.start_date, s.end_date, pb.num_people, pb.subtotal
  FROM package_bookings pb
  JOIN package_schedules s ON s.schedule_id = pb.schedule_id
  JOIN tour_packages p     ON p.package_id = s.package_id
 WHERE pb.booking_id = %(booking_id)s
 ORDER BY s.start_date
"""

REVIEWED_PACKAGES_SQL = "SELECT package_id FROM reviews WHERE user_id = %(user_id)s"

DETAIL_TRAVELERS_SQL = """
SELECT t.traveler_id, t.full_name, t.passport_no, t.date_of_birth
  FROM booking_travelers bt
  JOIN travelers t ON t.traveler_id = bt.traveler_id
 WHERE bt.booking_id = %(booking_id)s
 ORDER BY t.traveler_id
"""

DETAIL_PAYMENTS_SQL = """
SELECT payment_id, method, status, amount, paid_at
  FROM payments
 WHERE booking_id = %(booking_id)s
 ORDER BY paid_at, payment_id
"""


async def get_booking_detail(db: Database, user: dict, booking_id: int) -> dict:
    params = {"booking_id": booking_id}
    booking = await db.fetch_one(BOOKING_SQL, params)
    is_admin = user["role"] == "admin"
    if booking is None or (booking["user_id"] != user["user_id"] and not is_admin):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")

    flights = await db.fetch_all(DETAIL_FLIGHTS_SQL, params)
    hotels = await db.fetch_all(DETAIL_HOTELS_SQL, params)
    package_rows = await db.fetch_all(DETAIL_PACKAGES_SQL, params)

    reviewed = {row["package_id"] for row in await db.fetch_all(REVIEWED_PACKAGES_SQL,
                                                                {"user_id": booking["user_id"]})}
    packages = [
        {**row, "can_review": booking["status"] == "completed" and row["package_id"] not in reviewed}
        for row in package_rows
    ]

    travelers = await db.fetch_all(DETAIL_TRAVELERS_SQL, params)
    payments = await db.fetch_all(DETAIL_PAYMENTS_SQL, params)

    start_dates = ([f["depart_time"].date() for f in flights] + [h["check_in"] for h in hotels]
                   + [p["start_date"] for p in package_rows])
    can_cancel = booking["status"] in ("pending", "confirmed") and (is_admin or min(start_dates) > date.today())

    return {
        "booking_id": booking["booking_id"],
        "booking_code": booking["booking_code"],
        "status": booking["status"],
        "total_amount": booking["total_amount"],
        "created_at": booking["created_at"],
        "can_cancel": can_cancel,
        "flights": flights,
        "hotels": hotels,
        "packages": packages,
        "travelers": travelers,
        "payments": payments,
    }



REVIEW_EXISTS_SQL = """
SELECT review_id
  FROM reviews
 WHERE user_id = %(user_id)s AND package_id = %(package_id)s
"""

INSERT_REVIEW_SQL = """
INSERT INTO reviews (user_id, package_id, rating, comment)
VALUES (%(user_id)s, %(package_id)s, %(rating)s, %(comment)s)
"""


async def create_review(db: Database, user: dict, data: ReviewCreate) -> dict:
    params = {"user_id": user["user_id"], "package_id": data.package_id}
    if await db.fetch_value(REVIEW_EXISTS_SQL, params) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already reviewed this package")

    review_id = await db.insert(INSERT_REVIEW_SQL, {**params, "rating": data.rating, "comment": data.comment})
    await db.commit()
    return {"review_id": review_id}
