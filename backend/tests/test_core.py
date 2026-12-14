
import asyncio

from app.core.database import Database, get_pool
from app.core.deps import DB, AdminUser, CurrentUser
from app.core.security import create_token, verify_password
from app.main import app
from tests.helpers import check, client, finish, verify



@app.get("/_t/me")
async def t_me(user: CurrentUser):
    return {"user_id": user["user_id"], "role": user["role"]}


@app.get("/_t/admin")
async def t_admin(admin: AdminUser):
    return {"ok": True}


@app.get("/_t/session")
async def t_session(db: DB):
    return await db.fetch_one("SELECT @@transaction_isolation AS isolation, @@collation_connection AS collation")


@app.get("/_t/dup")
async def t_dup(db: DB):
    await db.execute("INSERT INTO users (email, password_hash, full_name) VALUES ('admin@travelgo.com', 'x', 'x')")


@app.get("/_t/check")
async def t_check(db: DB):
    await db.execute("UPDATE flights SET arrive_time = depart_time - INTERVAL 1 HOUR WHERE flight_id = 1")


@app.get("/_t/signal")
async def t_signal(db: DB):
    await db.execute("CALL sp_cancel_booking(999999, 1, 0)")


@app.get("/_t/fk-parent")
async def t_fk_parent(db: DB):
    await db.execute("DELETE FROM airlines WHERE airline_id = 1")


@app.get("/_t/fk-child")
async def t_fk_child(db: DB):
    await db.execute("INSERT INTO hotels (destination_id, name, address, star_rating) VALUES (999, 'x', 'x', 3)")


USER_BY_EMAIL = "SELECT user_id, role, password_hash FROM users WHERE email = %(email)s"


async def main():
    pool = await get_pool()
    async with pool.acquire() as conn:
        db = Database(conn)
        admin = await db.fetch_one(USER_BY_EMAIL, {"email": "admin@travelgo.com"})
        andi = await db.fetch_one(USER_BY_EMAIL, {"email": "andi@example.com"})
        await db.rollback()
    verify("query users with SQL", admin is not None and andi is not None and admin["role"] == "admin")
    verify("bcrypt: right password", await verify_password("Admin@123", admin["password_hash"]))
    verify("bcrypt: wrong password", not await verify_password("wrong", admin["password_hash"]))

    admin_token, andi_token = create_token(admin), create_token(andi)
    async with client() as c:
        r = check("openapi.json", await c.get("/openapi.json"), 200, False)
        verify("  title", r.json()["info"]["title"] == "TravelGo API")

        r = check("session settings of a request's connection", await c.get("/_t/session"), 200)
        verify("  isolation is READ COMMITTED", r.json()["isolation"] == "READ-COMMITTED")
        verify("  collation matches the database", r.json()["collation"] == "utf8mb4_0900_ai_ci")

        check("no token -> 401", await c.get("/_t/me"), 401)
        check("fake token -> 401", await c.get("/_t/me", headers={"Authorization": "Bearer fake-token"}), 401)
        check("customer token -> 200", await c.get("/_t/me", headers={"Authorization": f"Bearer {andi_token}"}), 200)
        check("customer on admin route -> 403", await c.get("/_t/admin", headers={"Authorization": f"Bearer {andi_token}"}), 403)
        check("admin on admin route -> 200", await c.get("/_t/admin", headers={"Authorization": f"Bearer {admin_token}"}), 200)

        check("1062 duplicate -> 409", await c.get("/_t/dup"), 409)
        r = check("3819 CHECK -> 400", await c.get("/_t/check"), 400)
        verify("  CHECK message", r.json().get("detail") == "Arrival must be after departure")
        check("1644 SIGNAL -> 409", await c.get("/_t/signal"), 409)
        r = check("1217 FK parent row -> 409", await c.get("/_t/fk-parent"), 409)
        verify("  errno 1217 for the app account", r.json().get("mysql_errno") == 1217)
        r = check("1216 FK missing row -> 400", await c.get("/_t/fk-child"), 400)
        verify("  errno 1216 for the app account", r.json().get("mysql_errno") == 1216)
    await finish()


if __name__ == "__main__":
    asyncio.run(main())
