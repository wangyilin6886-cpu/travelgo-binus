# =====================================================================
# tests/test_core.py —— core/ 骨架：数据库连接、bcrypt、令牌依赖、MySQL 错误翻译
#
# 运行：.venv\Scripts\python -m tests.test_core
#
# 权限依赖和错误翻译还没有现成的接口能单独测，所以测试开头往 app 上临时加几个路由（/_t/...），
# 它们只存在于这个测试进程里，不会出现在真正运行的后端中。
# 会出错的那几个路由（插入重复邮箱、违反 CHECK、外键……）都没有 commit，请求结束时会话自动回滚，数据库不会被改。
# =====================================================================

import asyncio

from sqlalchemy import select, text

from app.core.database import SessionLocal
from app.core.deps import DB, AdminUser, CurrentUser
from app.core.security import create_token, verify_password
from app.main import app
from app.models import User
from tests.helpers import check, client, finish, verify


# ---------- 临时路由 ----------

@app.get("/_t/me")
async def t_me(user: CurrentUser):
    """要求登录。"""
    return {"user_id": user.user_id, "role": user.role}


@app.get("/_t/admin")
async def t_admin(admin: AdminUser):
    """要求管理员。"""
    return {"ok": True}


@app.get("/_t/dup")
async def t_dup(db: DB):
    """唯一约束：邮箱重复 → 1062 → 409。"""
    await db.execute(text("INSERT INTO users (email, password_hash, full_name) VALUES ('admin@travelgo.com', 'x', 'x')"))


@app.get("/_t/check")
async def t_check(db: DB):
    """CHECK 约束：到达早于起飞 → 3819 → 400 + 约束对应的提示。"""
    await db.execute(text("UPDATE flights SET arrive_time = depart_time - INTERVAL 1 HOUR WHERE flight_id = 1"))


@app.get("/_t/signal")
async def t_signal(db: DB):
    """存储过程里的 SIGNAL：订单不存在 → 1644 → 409。"""
    await db.execute(text("CALL sp_cancel_booking(999999, 1, 0)"))


@app.get("/_t/fk-parent")
async def t_fk_parent(db: DB):
    """删除被外键引用的行（Garuda 还有航班）→ 普通账号收到 1217 → 409。"""
    await db.execute(text("DELETE FROM airlines WHERE airline_id = 1"))


@app.get("/_t/fk-child")
async def t_fk_child(db: DB):
    """引用不存在的行（城市 999）→ 普通账号收到 1216 → 400。"""
    await db.execute(text("INSERT INTO hotels (destination_id, name, address, star_rating) VALUES (999, 'x', 'x', 3)"))


async def main():
    # ---------- 不经过接口：ORM 查询和 bcrypt ----------
    async with SessionLocal() as db:
        admin = await db.scalar(select(User).where(User.email == "admin@travelgo.com"))
        andi = await db.scalar(select(User).where(User.email == "andi@example.com"))
    verify("query users via ORM", admin is not None and andi is not None and admin.role == "admin")
    verify("bcrypt: right password", await verify_password("Admin@123", admin.password_hash))
    verify("bcrypt: wrong password", not await verify_password("wrong", admin.password_hash))

    admin_token, andi_token = create_token(admin), create_token(andi)
    async with client() as c:
        r = check("openapi.json", await c.get("/openapi.json"), 200, False)
        verify("  title", r.json()["info"]["title"] == "TravelGo API")

        # ---------- 令牌依赖 ----------
        check("no token -> 401", await c.get("/_t/me"), 401)
        check("fake token -> 401", await c.get("/_t/me", headers={"Authorization": "Bearer fake-token"}), 401)
        check("customer token -> 200", await c.get("/_t/me", headers={"Authorization": f"Bearer {andi_token}"}), 200)
        check("customer on admin route -> 403", await c.get("/_t/admin", headers={"Authorization": f"Bearer {andi_token}"}), 403)
        check("admin on admin route -> 200", await c.get("/_t/admin", headers={"Authorization": f"Bearer {admin_token}"}), 200)

        # ---------- MySQL 错误翻译（core/errors.py） ----------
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
