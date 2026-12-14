
from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status

from app.core.database import Database
from app.core.pagination import paginate
from app.schemas.admin import AirlineIn, DestinationIn, FlightIn, HotelIn, PackageIn, RoomTypeIn, ScheduleIn
from app.services.crud import contains_pattern, count_text, get_or_404



DESTINATION_COLUMNS = "destination_id, city, country, airport_code, description, image_url"


async def get_destination(db: Database, destination_id: int) -> dict:
    return await db.fetch_one(f"SELECT {DESTINATION_COLUMNS} FROM destinations WHERE destination_id = %(id)s",
                              {"id": destination_id})


async def list_destinations(db: Database) -> list[dict]:
    return await db.fetch_all(f"SELECT {DESTINATION_COLUMNS} FROM destinations ORDER BY destination_id")


AIRPORT_CODE_TAKEN_SQL = """
SELECT city
  FROM destinations
 WHERE airport_code = %(code)s
   AND (%(exclude_id)s IS NULL OR destination_id <> %(exclude_id)s)
"""


async def check_airport_code(db: Database, code: str, exclude_id: int | None = None) -> None:
    city = await db.fetch_value(AIRPORT_CODE_TAKEN_SQL, {"code": code, "exclude_id": exclude_id})
    if city is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Airport code {code} is already used by {city}")


INSERT_DESTINATION_SQL = """
INSERT INTO destinations (city, country, airport_code, description, image_url)
VALUES (%(city)s, %(country)s, %(airport_code)s, %(description)s, %(image_url)s)
"""

UPDATE_DESTINATION_SQL = """
UPDATE destinations
   SET city = %(city)s, country = %(country)s, airport_code = %(airport_code)s,
       description = %(description)s, image_url = %(image_url)s
 WHERE destination_id = %(id)s
"""


async def create_destination(db: Database, data: DestinationIn) -> dict:
    await check_airport_code(db, data.airport_code)
    destination_id = await db.insert(INSERT_DESTINATION_SQL, data.model_dump())
    await db.commit()
    return await get_destination(db, destination_id)


async def update_destination(db: Database, destination_id: int, data: DestinationIn) -> dict:
    await get_or_404(db, "destinations", destination_id, "Destination")
    await check_airport_code(db, data.airport_code, exclude_id=destination_id)
    await db.execute(UPDATE_DESTINATION_SQL, {**data.model_dump(), "id": destination_id})
    await db.commit()
    return await get_destination(db, destination_id)


DESTINATION_USAGE_SQL = """
SELECT (SELECT COUNT(*) FROM flights WHERE origin_id = %(id)s OR dest_id = %(id)s) AS flights,
       (SELECT COUNT(*) FROM hotels WHERE destination_id = %(id)s) AS hotels,
       (SELECT COUNT(*) FROM tour_packages WHERE destination_id = %(id)s) AS packages
"""


async def delete_destination(db: Database, destination_id: int) -> None:
    destination = await get_or_404(db, "destinations", destination_id, "Destination")
    usage = await db.fetch_one(DESTINATION_USAGE_SQL, {"id": destination_id})

    counts = ((usage["flights"], "flight"), (usage["hotels"], "hotel"), (usage["packages"], "package"))
    used = [count_text(n, word) for n, word in counts if n]
    if used:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete {destination['city']}: it is used by {', '.join(used)}")

    await db.execute("DELETE FROM destinations WHERE destination_id = %(id)s", {"id": destination_id})
    await db.commit()



AIRLINES_SQL = """
SELECT a.airline_id, a.name, a.code, COUNT(f.flight_id) AS flight_count
  FROM airlines a
  LEFT JOIN flights f ON f.airline_id = a.airline_id
 GROUP BY a.airline_id
 ORDER BY a.code
"""


async def list_airlines(db: Database) -> list[dict]:
    return await db.fetch_all(AIRLINES_SQL)


async def get_airline(db: Database, airline_id: int) -> dict:
    return await db.fetch_one("SELECT airline_id, name, code FROM airlines WHERE airline_id = %(id)s",
                              {"id": airline_id})


AIRLINE_CODE_TAKEN_SQL = """
SELECT name
  FROM airlines
 WHERE code = %(code)s
   AND (%(exclude_id)s IS NULL OR airline_id <> %(exclude_id)s)
"""


async def check_airline_code(db: Database, code: str, exclude_id: int | None = None) -> None:
    name = await db.fetch_value(AIRLINE_CODE_TAKEN_SQL, {"code": code, "exclude_id": exclude_id})
    if name is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Airline code {code} is already used by {name}")


async def create_airline(db: Database, data: AirlineIn) -> dict:
    await check_airline_code(db, data.code)
    airline_id = await db.insert("INSERT INTO airlines (name, code) VALUES (%(name)s, %(code)s)", data.model_dump())
    await db.commit()
    return await get_airline(db, airline_id)


async def update_airline(db: Database, airline_id: int, data: AirlineIn) -> dict:
    await get_or_404(db, "airlines", airline_id, "Airline")
    await check_airline_code(db, data.code, exclude_id=airline_id)
    await db.execute("UPDATE airlines SET name = %(name)s, code = %(code)s WHERE airline_id = %(id)s",
                     {**data.model_dump(), "id": airline_id})
    await db.commit()
    return await get_airline(db, airline_id)


async def delete_airline(db: Database, airline_id: int) -> None:
    airline = await get_or_404(db, "airlines", airline_id, "Airline")
    flights = await db.fetch_value("SELECT COUNT(*) AS n FROM flights WHERE airline_id = %(id)s", {"id": airline_id})
    if flights:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete {airline['name']}: it is used by {count_text(flights, 'flight')}")
    await db.execute("DELETE FROM airlines WHERE airline_id = %(id)s", {"id": airline_id})
    await db.commit()



ADMIN_FLIGHT_SELECT = """
SELECT f.flight_id, f.airline_id, a.code AS airline_code, f.flight_no,
       f.origin_id, f.dest_id, o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.arrive_time, f.price, f.total_seats, f.available_seats,
       f.total_seats - f.available_seats AS seats_sold, f.is_active
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id
"""


async def list_flights(db: Database, flight_no: str | None, airline_id: int | None,
                       day: date | None, page: int, size: int) -> dict:
    where, params = [], {}
    if flight_no:
        where.append("f.flight_no LIKE %(flight_no)s")
        params["flight_no"] = contains_pattern(flight_no.strip())
    if airline_id:
        where.append("f.airline_id = %(airline_id)s")
        params["airline_id"] = airline_id
    if day:
        where.append("f.depart_time >= %(day_start)s AND f.depart_time < %(day_end)s")
        params["day_start"] = datetime.combine(day, time.min)
        params["day_end"] = params["day_start"] + timedelta(days=1)

    where_sql = f" WHERE {' AND '.join(where)}" if where else ""
    sql = f"{ADMIN_FLIGHT_SELECT}{where_sql} ORDER BY f.depart_time, f.flight_id"
    return await paginate(db, sql, params, page, size)


async def get_admin_flight(db: Database, flight_id: int) -> dict:
    return await db.fetch_one(f"{ADMIN_FLIGHT_SELECT} WHERE f.flight_id = %(id)s", {"id": flight_id})


FLIGHT_TAKEN_SQL = """
SELECT flight_id
  FROM flights
 WHERE flight_no = %(flight_no)s AND depart_time = %(depart_time)s
   AND (%(exclude_id)s IS NULL OR flight_id <> %(exclude_id)s)
"""


async def check_flight(db: Database, data: FlightIn, exclude_id: int | None = None) -> None:
    code = await db.fetch_value("SELECT code FROM airlines WHERE airline_id = %(id)s", {"id": data.airline_id})
    if code is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Airline not found")
    if not data.flight_no.startswith(code):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Flight number must start with the airline code {code}")

    taken = await db.fetch_value(FLIGHT_TAKEN_SQL, {"flight_no": data.flight_no, "depart_time": data.depart_time,
                                                    "exclude_id": exclude_id})
    if taken is not None:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Flight {data.flight_no} already departs at {data.depart_time:%Y-%m-%d %H:%M}")


INSERT_FLIGHT_SQL = """
INSERT INTO flights (airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats)
VALUES (%(airline_id)s, %(flight_no)s, %(origin_id)s, %(dest_id)s,
        %(depart_time)s, %(arrive_time)s, %(price)s, %(total_seats)s)
"""

UPDATE_FLIGHT_SQL = """
UPDATE flights
   SET airline_id = %(airline_id)s, flight_no = %(flight_no)s, origin_id = %(origin_id)s, dest_id = %(dest_id)s,
       depart_time = %(depart_time)s, arrive_time = %(arrive_time)s, price = %(price)s,
       total_seats = %(total_seats)s
 WHERE flight_id = %(id)s
"""


async def create_flight(db: Database, data: FlightIn) -> dict:
    if data.depart_time <= datetime.now():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Departure must be in the future")
    await check_flight(db, data)
    flight_id = await db.insert(INSERT_FLIGHT_SQL, data.model_dump())
    await db.commit()
    return await get_admin_flight(db, flight_id)


async def update_flight(db: Database, flight_id: int, data: FlightIn) -> dict:
    await get_or_404(db, "flights", flight_id, "Flight")
    await check_flight(db, data, exclude_id=flight_id)
    await db.execute(UPDATE_FLIGHT_SQL, {**data.model_dump(), "id": flight_id})
    await db.commit()
    return await get_admin_flight(db, flight_id)


async def set_flight_active(db: Database, flight_id: int, is_active: bool) -> None:
    await get_or_404(db, "flights", flight_id, "Flight")
    await db.execute("UPDATE flights SET is_active = %(is_active)s WHERE flight_id = %(id)s",
                     {"is_active": is_active, "id": flight_id})
    await db.commit()


async def delete_flight(db: Database, flight_id: int) -> None:
    flight = await get_or_404(db, "flights", flight_id, "Flight")
    bookings = await db.fetch_value("SELECT COUNT(*) AS n FROM flight_bookings WHERE flight_id = %(id)s",
                                    {"id": flight_id})
    if bookings:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete flight {flight['flight_no']}: it is used by "
                            f"{count_text(bookings, 'booking')}; deactivate it instead")
    await db.execute("DELETE FROM flights WHERE flight_id = %(id)s", {"id": flight_id})
    await db.commit()



HOTELS_SQL = """
SELECT h.hotel_id, h.name, h.destination_id, d.city, h.star_rating,
       COUNT(rt.room_type_id) AS room_type_count, h.is_active
  FROM hotels h
  JOIN destinations d     ON d.destination_id = h.destination_id
  LEFT JOIN room_types rt ON rt.hotel_id = h.hotel_id
 GROUP BY h.hotel_id
 ORDER BY h.hotel_id
"""


async def list_hotels(db: Database) -> list[dict]:
    return await db.fetch_all(HOTELS_SQL)


ADMIN_HOTEL_SQL = """
SELECT hotel_id, destination_id, name, address, star_rating, description, image_url, is_active
  FROM hotels
 WHERE hotel_id = %(id)s
"""

ROOM_TYPE_COLUMNS = "room_type_id, name, capacity, price_per_night, total_rooms"


async def get_admin_hotel(db: Database, hotel_id: int) -> dict:
    hotel = await db.fetch_one(ADMIN_HOTEL_SQL, {"id": hotel_id})
    if hotel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Hotel not found")

    room_types = await db.fetch_all(
        f"SELECT {ROOM_TYPE_COLUMNS} FROM room_types WHERE hotel_id = %(id)s ORDER BY price_per_night, room_type_id",
        {"id": hotel_id})
    return {**hotel, "room_types": room_types}


INSERT_HOTEL_SQL = """
INSERT INTO hotels (destination_id, name, address, star_rating, description, image_url)
VALUES (%(destination_id)s, %(name)s, %(address)s, %(star_rating)s, %(description)s, %(image_url)s)
"""

UPDATE_HOTEL_SQL = """
UPDATE hotels
   SET destination_id = %(destination_id)s, name = %(name)s, address = %(address)s,
       star_rating = %(star_rating)s, description = %(description)s, image_url = %(image_url)s
 WHERE hotel_id = %(id)s
"""


async def create_hotel(db: Database, data: HotelIn) -> dict:
    hotel_id = await db.insert(INSERT_HOTEL_SQL, data.model_dump())
    await db.commit()
    return await get_admin_hotel(db, hotel_id)


async def update_hotel(db: Database, hotel_id: int, data: HotelIn) -> dict:
    await get_or_404(db, "hotels", hotel_id, "Hotel")
    await db.execute(UPDATE_HOTEL_SQL, {**data.model_dump(), "id": hotel_id})
    await db.commit()
    return await get_admin_hotel(db, hotel_id)


async def set_hotel_active(db: Database, hotel_id: int, is_active: bool) -> None:
    await get_or_404(db, "hotels", hotel_id, "Hotel")
    await db.execute("UPDATE hotels SET is_active = %(is_active)s WHERE hotel_id = %(id)s",
                     {"is_active": is_active, "id": hotel_id})
    await db.commit()



ROOM_NAME_TAKEN_SQL = """
SELECT room_type_id
  FROM room_types
 WHERE hotel_id = %(hotel_id)s AND name = %(name)s
   AND (%(exclude_id)s IS NULL OR room_type_id <> %(exclude_id)s)
"""


async def check_room_type_name(db: Database, hotel_id: int, name: str, exclude_id: int | None = None) -> None:
    taken = await db.fetch_value(ROOM_NAME_TAKEN_SQL, {"hotel_id": hotel_id, "name": name, "exclude_id": exclude_id})
    if taken is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This hotel already has a room type called {name}")


FUTURE_STAYS_SQL = """
SELECT hb.check_in, hb.check_out, hb.num_rooms
  FROM hotel_bookings hb
  JOIN bookings b ON b.booking_id = hb.booking_id
 WHERE hb.room_type_id = %(room_type_id)s
   AND b.status <> 'cancelled'
   AND hb.check_out > %(today)s
"""


async def busiest_night(db: Database, room_type_id: int) -> tuple[int, date | None]:
    today = date.today()
    stays = await db.fetch_all(FUTURE_STAYS_SQL, {"room_type_id": room_type_id, "today": today})

    rooms_by_night: dict[date, int] = {}
    for stay in stays:
        night = max(stay["check_in"], today)
        while night < stay["check_out"]:
            rooms_by_night[night] = rooms_by_night.get(night, 0) + stay["num_rooms"]
            night += timedelta(days=1)

    if not rooms_by_night:
        return 0, None
    night = max(rooms_by_night, key=rooms_by_night.get)
    return rooms_by_night[night], night


async def get_room_type(db: Database, room_type_id: int) -> dict:
    return await db.fetch_one(f"SELECT {ROOM_TYPE_COLUMNS} FROM room_types WHERE room_type_id = %(id)s",
                              {"id": room_type_id})


INSERT_ROOM_TYPE_SQL = """
INSERT INTO room_types (hotel_id, name, capacity, price_per_night, total_rooms)
VALUES (%(hotel_id)s, %(name)s, %(capacity)s, %(price_per_night)s, %(total_rooms)s)
"""

UPDATE_ROOM_TYPE_SQL = """
UPDATE room_types
   SET name = %(name)s, capacity = %(capacity)s, price_per_night = %(price_per_night)s,
       total_rooms = %(total_rooms)s
 WHERE room_type_id = %(id)s
"""


async def create_room_type(db: Database, hotel_id: int, data: RoomTypeIn) -> dict:
    await get_or_404(db, "hotels", hotel_id, "Hotel")
    await check_room_type_name(db, hotel_id, data.name)
    room_type_id = await db.insert(INSERT_ROOM_TYPE_SQL, {**data.model_dump(), "hotel_id": hotel_id})
    await db.commit()
    return await get_room_type(db, room_type_id)


async def update_room_type(db: Database, room_type_id: int, data: RoomTypeIn) -> dict:
    room = await get_or_404(db, "room_types", room_type_id, "Room type", for_update=True)
    await check_room_type_name(db, room["hotel_id"], data.name, exclude_id=room_type_id)

    booked, night = await busiest_night(db, room_type_id)
    if data.total_rooms < booked:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"{count_text(booked, 'room')} already booked on {night}; "
                            f"total rooms cannot be lower than that")

    await db.execute(UPDATE_ROOM_TYPE_SQL, {**data.model_dump(), "id": room_type_id})
    await db.commit()
    return await get_room_type(db, room_type_id)


async def delete_room_type(db: Database, room_type_id: int) -> None:
    room = await get_or_404(db, "room_types", room_type_id, "Room type")
    bookings = await db.fetch_value("SELECT COUNT(*) AS n FROM hotel_bookings WHERE room_type_id = %(id)s",
                                    {"id": room_type_id})
    if bookings:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete room type {room['name']}: it is used by {count_text(bookings, 'booking')}")
    await db.execute("DELETE FROM room_types WHERE room_type_id = %(id)s", {"id": room_type_id})
    await db.commit()



PACKAGES_SQL = """
SELECT p.package_id, p.title, p.destination_id, d.city, p.duration_days, p.base_price, p.image_url,
       COUNT(s.schedule_id) AS schedule_count, p.is_active
  FROM tour_packages p
  JOIN destinations d            ON d.destination_id = p.destination_id
  LEFT JOIN package_schedules s ON s.package_id = p.package_id
 GROUP BY p.package_id
 ORDER BY p.package_id
"""


async def list_packages(db: Database) -> list[dict]:
    return await db.fetch_all(PACKAGES_SQL)


ADMIN_PACKAGE_SQL = """
SELECT package_id, destination_id, title, description, itinerary, duration_days, base_price, image_url, is_active
  FROM tour_packages
 WHERE package_id = %(id)s
"""

SCHEDULE_COLUMNS = "schedule_id, start_date, end_date, total_slots, available_slots"


async def get_admin_package(db: Database, package_id: int) -> dict:
    package = await db.fetch_one(ADMIN_PACKAGE_SQL, {"id": package_id})
    if package is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package not found")

    schedules = await db.fetch_all(
        f"SELECT {SCHEDULE_COLUMNS} FROM package_schedules WHERE package_id = %(id)s ORDER BY start_date",
        {"id": package_id})
    return {**package, "schedules": schedules}


INSERT_PACKAGE_SQL = """
INSERT INTO tour_packages (destination_id, title, description, itinerary, duration_days, base_price, image_url)
VALUES (%(destination_id)s, %(title)s, %(description)s, %(itinerary)s,
        %(duration_days)s, %(base_price)s, %(image_url)s)
"""

UPDATE_PACKAGE_SQL = """
UPDATE tour_packages
   SET destination_id = %(destination_id)s, title = %(title)s, description = %(description)s,
       itinerary = %(itinerary)s, duration_days = %(duration_days)s, base_price = %(base_price)s,
       image_url = %(image_url)s
 WHERE package_id = %(id)s
"""


async def create_package(db: Database, data: PackageIn) -> dict:
    package_id = await db.insert(INSERT_PACKAGE_SQL, data.model_dump())
    await db.commit()
    return await get_admin_package(db, package_id)


async def update_package(db: Database, package_id: int, data: PackageIn) -> dict:
    await get_or_404(db, "tour_packages", package_id, "Package")
    await db.execute(UPDATE_PACKAGE_SQL, {**data.model_dump(), "id": package_id})
    await db.commit()
    return await get_admin_package(db, package_id)


async def set_package_active(db: Database, package_id: int, is_active: bool) -> None:
    await get_or_404(db, "tour_packages", package_id, "Package")
    await db.execute("UPDATE tour_packages SET is_active = %(is_active)s WHERE package_id = %(id)s",
                     {"is_active": is_active, "id": package_id})
    await db.commit()



SCHEDULE_TAKEN_SQL = """
SELECT schedule_id
  FROM package_schedules
 WHERE package_id = %(package_id)s AND start_date = %(start_date)s
   AND (%(exclude_id)s IS NULL OR schedule_id <> %(exclude_id)s)
"""


async def check_schedule(db: Database, package: dict, data: ScheduleIn, exclude_id: int | None = None) -> None:
    days = package["duration_days"]
    expected_end = data.start_date + timedelta(days=days - 1)
    if data.end_date != expected_end:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"This package lasts {count_text(days, 'day')}, "
                            f"so a departure on {data.start_date} must end on {expected_end}")

    taken = await db.fetch_value(SCHEDULE_TAKEN_SQL, {"package_id": package["package_id"],
                                                      "start_date": data.start_date, "exclude_id": exclude_id})
    if taken is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, f"This package already has a departure on {data.start_date}")


async def get_schedule(db: Database, schedule_id: int) -> dict:
    return await db.fetch_one(f"SELECT {SCHEDULE_COLUMNS} FROM package_schedules WHERE schedule_id = %(id)s",
                              {"id": schedule_id})


INSERT_SCHEDULE_SQL = """
INSERT INTO package_schedules (package_id, start_date, end_date, total_slots)
VALUES (%(package_id)s, %(start_date)s, %(end_date)s, %(total_slots)s)
"""

UPDATE_SCHEDULE_SQL = """
UPDATE package_schedules
   SET start_date = %(start_date)s, end_date = %(end_date)s, total_slots = %(total_slots)s
 WHERE schedule_id = %(id)s
"""


async def create_schedule(db: Database, package_id: int, data: ScheduleIn) -> dict:
    package = await get_or_404(db, "tour_packages", package_id, "Package")
    if data.start_date <= date.today():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "A new departure must start after today")
    await check_schedule(db, package, data)

    schedule_id = await db.insert(INSERT_SCHEDULE_SQL, {**data.model_dump(), "package_id": package_id})
    await db.commit()
    return await get_schedule(db, schedule_id)


async def update_schedule(db: Database, schedule_id: int, data: ScheduleIn) -> dict:
    schedule = await get_or_404(db, "package_schedules", schedule_id, "Departure")
    package = await db.fetch_one("SELECT package_id, duration_days FROM tour_packages WHERE package_id = %(id)s",
                                 {"id": schedule["package_id"]})
    await check_schedule(db, package, data, exclude_id=schedule_id)
    await db.execute(UPDATE_SCHEDULE_SQL, {**data.model_dump(), "id": schedule_id})
    await db.commit()
    return await get_schedule(db, schedule_id)


async def delete_schedule(db: Database, schedule_id: int) -> None:
    schedule = await get_or_404(db, "package_schedules", schedule_id, "Departure")
    bookings = await db.fetch_value("SELECT COUNT(*) AS n FROM package_bookings WHERE schedule_id = %(id)s",
                                    {"id": schedule_id})
    if bookings:
        raise HTTPException(status.HTTP_409_CONFLICT,
                            f"Cannot delete the departure on {schedule['start_date']}: "
                            f"it is used by {count_text(bookings, 'booking')}")
    await db.execute("DELETE FROM package_schedules WHERE schedule_id = %(id)s", {"id": schedule_id})
    await db.commit()
