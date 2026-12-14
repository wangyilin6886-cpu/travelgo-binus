
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pymysql.err import MySQLError

MYSQL_ERRORS = {
    1644: (409, None),
    1062: (409, "This value already exists"),
    1451: (409, "This record is used by other data and cannot be deleted; deactivate it instead"),
    1217: (409, "This record is used by other data and cannot be deleted; deactivate it instead"),
    1452: (400, "A referenced record does not exist"),
    1216: (400, "A referenced record does not exist"),
    3819: (400, None),
    1213: (409, "Please try again"),
    1205: (409, "Please try again"),
}

CHECK_MESSAGES = {
    "chk_flights_time": "Arrival must be after departure",
    "chk_flights_route": "Origin and destination must be different",
    "chk_flights_price": "Price must be greater than 0",
    "chk_flights_seats": "Total seats cannot be lower than the seats already sold",
    "chk_hotels_star": "Star rating must be between 1 and 5",
    "chk_room_types_capacity": "Room capacity must be at least 1",
    "chk_room_types_price": "Price per night must be greater than 0",
    "chk_room_types_rooms": "Total rooms must be at least 1",
    "chk_tour_packages_duration": "Duration must be at least 1 day",
    "chk_tour_packages_price": "Price must be greater than 0",
    "chk_schedules_dates": "End date cannot be before start date",
    "chk_schedules_slots": "Total slots cannot be lower than the slots already sold",
    "chk_hb_dates": "Check-out must be after check-in",
    "chk_reviews_rating": "Rating must be between 1 and 5",
}


def register_error_handlers(app: FastAPI) -> None:

    @app.exception_handler(MySQLError)
    async def mysql_error(request: Request, exc: MySQLError):
        errno, text = (tuple(exc.args) + (None, None))[:2]
        if not isinstance(errno, int):
            errno, text = None, None

        status, message = MYSQL_ERRORS.get(errno, (500, "Database error"))

        if errno == 3819:
            message = next((m for name, m in CHECK_MESSAGES.items() if name in str(text)), text)

        return JSONResponse(status_code=status, content={"detail": message or text, "mysql_errno": errno})
