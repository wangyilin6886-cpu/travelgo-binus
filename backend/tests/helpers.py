
import sys

import aiomysql
import httpx

from app.core.database import close_pool, get_pool
from app.main import app

ADMIN = ("admin@travelgo.com", "Admin@123")
ANDI = ("andi@example.com", "Customer@123")
CUSTOMER_PASSWORD = "Customer@123"

results: list[bool] = []


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def check(label: str, response: httpx.Response, expected_status: int, show: bool = True) -> httpx.Response:
    ok = response.status_code == expected_status
    results.append(ok)
    body = response.text[:200] if show else ""
    print(f"{'PASS' if ok else 'FAIL'}  {label}: {response.status_code} {body}")
    return response


def verify(label: str, condition, extra="") -> None:
    ok = bool(condition)
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {label} {extra}")


async def q(sql: str, **params) -> list:
    pool = await get_pool()
    async with pool.acquire() as conn:
        try:
            async with conn.cursor(aiomysql.Cursor) as cur:
                await cur.execute(sql, params or None)
                return list(await cur.fetchall())
        finally:
            await conn.rollback()


async def x(sql: str, **params) -> None:
    pool = await get_pool()
    async with pool.acquire() as conn:
        try:
            async with conn.cursor() as cur:
                await cur.execute(sql, params or None)
            await conn.commit()
        except Exception:
            await conn.rollback()
            raise


async def login(c: httpx.AsyncClient, email: str, password: str) -> dict:
    r = await c.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def traveler(name: str, passport: str, dob: str = "1990-01-01") -> dict:
    return {"full_name": name, "passport_no": passport, "date_of_birth": dob}


async def delete_bookings(booking_ids) -> None:
    ids = sorted(set(booking_ids))
    for booking_id in ids:
        status = (await q("SELECT status FROM bookings WHERE booking_id = %(b)s", b=booking_id))[0][0]
        if status in ("pending", "confirmed"):
            await x("CALL sp_cancel_booking(%(b)s, 0, TRUE)", b=booking_id)
    if not ids:
        return
    for table in ("payments", "booking_travelers", "flight_bookings", "hotel_bookings", "package_bookings", "bookings"):
        await x(f"DELETE FROM {table} WHERE booking_id IN %(ids)s", ids=tuple(ids))


async def bookings_of_test_travelers(passport_prefix: str) -> list[int]:
    rows = await q("""SELECT DISTINCT bt.booking_id FROM booking_travelers bt
                        JOIN travelers t ON t.traveler_id = bt.traveler_id
                       WHERE t.passport_no LIKE %(p)s""", p=passport_prefix + "%")
    return [r[0] for r in rows]


async def abort(reason: str) -> None:
    print(f"ABORT: {reason}")
    await close_pool()
    sys.exit(2)


async def finish() -> None:
    await close_pool()
    passed = sum(results)
    print(f"\n{passed}/{len(results)} passed")
    if passed != len(results):
        sys.exit(1)
