
import csv
import io
from datetime import date, timedelta

from app.core.database import Database
from app.services import booking_service
from app.services.crud import contains_pattern, get_or_404



FILTERS = """
 WHERE (%(status)s IS NULL OR b.status = %(status)s)
   AND (%(date_from)s IS NULL OR b.created_at >= %(date_from)s)
   AND (%(date_end)s IS NULL OR b.created_at < %(date_end)s)
   AND (%(q)s IS NULL OR b.booking_code LIKE %(q)s OR u.full_name LIKE %(q)s)
"""

BOOKINGS_SQL = f"""
SELECT b.booking_id, b.booking_code, u.full_name AS customer_name, u.email AS customer_email,
       b.created_at, b.status, b.total_amount,
       GROUP_CONCAT(DISTINCT i.item_type ORDER BY i.item_type) AS item_types,
       MIN(i.start_date) AS trip_start, MAX(i.end_date) AS trip_end
  FROM bookings b
  JOIN users u           ON u.user_id = b.user_id
  JOIN v_booking_items i ON i.booking_id = b.booking_id
{FILTERS}
 GROUP BY b.booking_id
 ORDER BY b.created_at DESC, b.booking_id DESC
"""

PAGE_SQL = BOOKINGS_SQL + " LIMIT %(limit)s OFFSET %(offset)s"
EXPORT_SQL = BOOKINGS_SQL
COUNT_SQL = f"SELECT COUNT(*) AS total FROM bookings b JOIN users u ON u.user_id = b.user_id {FILTERS}"


def build_filters(booking_status: str | None, date_from: date | None, date_to: date | None,
                  q: str | None) -> dict:
    q = q.strip() if q else None
    return {
        "status": booking_status,
        "date_from": date_from,
        "date_end": date_to + timedelta(days=1) if date_to else None,
        "q": contains_pattern(q) if q else None,
    }



async def list_bookings(db: Database, filters: dict, page: int, size: int) -> dict:
    total = await db.fetch_value(COUNT_SQL, filters)
    rows = await db.fetch_all(PAGE_SQL, {**filters, "limit": size, "offset": (page - 1) * size})
    return {"items": rows, "total": total, "page": page, "size": size}


CUSTOMER_SQL = """
SELECT u.user_id, u.full_name, u.email, u.phone
  FROM bookings b
  JOIN users u ON u.user_id = b.user_id
 WHERE b.booking_id = %(booking_id)s
"""


async def get_booking(db: Database, admin: dict, booking_id: int) -> dict:
    detail = await booking_service.get_booking_detail(db, admin, booking_id)
    customer = await db.fetch_one(CUSTOMER_SQL, {"booking_id": booking_id})
    return {**detail, "customer": customer}


async def set_booking_status(db: Database, booking_id: int, new_status: str) -> None:
    await get_or_404(db, "bookings", booking_id, "Booking")
    await db.execute("UPDATE bookings SET status = %(status)s WHERE booking_id = %(id)s",
                     {"status": new_status, "id": booking_id})
    await db.commit()



CSV_HEADER = ["Booking code", "Booked at", "Customer", "Email", "Status", "Total (IDR)",
              "Items", "Trip start", "Trip end"]


def csv_cell(value):
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


async def export_bookings_csv(db: Database, filters: dict) -> str:
    rows = await db.fetch_all(EXPORT_SQL, filters)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_HEADER)
    for r in rows:
        writer.writerow([csv_cell(v) for v in (
            r["booking_code"],
            r["created_at"].strftime("%Y-%m-%d %H:%M"),
            r["customer_name"],
            r["customer_email"],
            r["status"],
            r["total_amount"],
            r["item_types"].replace(",", " + "),
            r["trip_start"],
            r["trip_end"],
        )])

    return "﻿" + buffer.getvalue()
