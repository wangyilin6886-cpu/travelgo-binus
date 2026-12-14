
from fastapi import HTTPException, status

from app.core.database import Database
from app.core.pagination import paginate
from app.services.crud import contains_pattern, get_or_404


async def list_users(db: Database, q: str | None, page: int, size: int) -> dict:
    q = q.strip() if q else None
    where_sql = "WHERE (u.full_name LIKE %(q)s OR u.email LIKE %(q)s)" if q else ""
    sql = f"""
        SELECT u.user_id, u.full_name, u.email, u.phone, u.role, u.is_active, u.created_at,
               COUNT(b.booking_id) AS booking_count
          FROM users u
          LEFT JOIN bookings b ON b.user_id = u.user_id
         {where_sql}
         GROUP BY u.user_id
         ORDER BY u.user_id
    """
    return await paginate(db, sql, {"q": contains_pattern(q) if q else None}, page, size)


USER_SQL = """
SELECT user_id, full_name, email, phone, role, is_active, created_at
  FROM users
 WHERE user_id = %(id)s
"""

USER_BOOKINGS_SQL = """
SELECT booking_id, booking_code, created_at, status, total_amount
  FROM bookings
 WHERE user_id = %(id)s
 ORDER BY created_at DESC, booking_id DESC
"""


async def get_user(db: Database, user_id: int) -> dict:
    user = await db.fetch_one(USER_SQL, {"id": user_id})
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    bookings = await db.fetch_all(USER_BOOKINGS_SQL, {"id": user_id})
    return {**user, "bookings": bookings}


async def set_user_active(db: Database, admin: dict, user_id: int, is_active: bool) -> None:
    if user_id == admin["user_id"] and not is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own account")
    await get_or_404(db, "users", user_id, "User")
    await db.execute("UPDATE users SET is_active = %(is_active)s WHERE user_id = %(id)s",
                     {"is_active": is_active, "id": user_id})
    await db.commit()
