
from fastapi import HTTPException, status

from app.core.database import Database

PRIMARY_KEYS = {
    "users": "user_id",
    "destinations": "destination_id",
    "airlines": "airline_id",
    "flights": "flight_id",
    "hotels": "hotel_id",
    "room_types": "room_type_id",
    "tour_packages": "package_id",
    "package_schedules": "schedule_id",
    "bookings": "booking_id",
    "reviews": "review_id",
}


async def get_or_404(db: Database, table: str, obj_id: int, name: str, for_update: bool = False) -> dict:
    key = PRIMARY_KEYS[table]
    lock = " FOR UPDATE" if for_update else ""
    row = await db.fetch_one(f"SELECT * FROM {table} WHERE {key} = %(id)s{lock}", {"id": obj_id})
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{name} not found")
    return row


def escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def contains_pattern(value: str) -> str:
    return f"%{escape_like(value)}%"


def count_text(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"
