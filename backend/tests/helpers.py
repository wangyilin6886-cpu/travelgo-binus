# =====================================================================
# tests/helpers.py —— 各测试文件共用的小工具
#
#   client()    建一个直接调用 app 的 HTTP 客户端
#   check()     检查一次请求的状态码，打印 PASS / FAIL
#   verify()    检查任意一个条件，打印 PASS / FAIL
#   q() / x()   绕过接口直接查数据库 / 改数据库（准备测试数据、核对结果、清理）
#   login()     登录，返回带令牌的请求头
#   delete_bookings() / bookings_of_test_travelers()  找出并清理测试订单
#   abort()     测试数据的标记已经存在时不跑，以退出码 2 结束
#   finish()    关闭连接池、打印「通过几项 / 共几项」，有失败就以退出码 1 结束（run_all 靠退出码判断）
# =====================================================================

import sys

import httpx
from sqlalchemy import text

from app.core.database import engine
from app.main import app

# 种子数据里的测试账号（database/02_seed.sql）
ADMIN = ("admin@travelgo.com", "Admin@123")
ANDI = ("andi@example.com", "Customer@123")   # 客户，user_id = 2
CUSTOMER_PASSWORD = "Customer@123"            # 所有种子客户的密码都是它

# 每一项检查的结果（True / False），finish() 时统计。每个测试文件在自己的进程里跑，互不影响
results: list[bool] = []


def client() -> httpx.AsyncClient:
    """返回一个 HTTP 客户端，请求直接交给本进程里的 app 处理，不经过网络。

    整个测试必须放在同一个 asyncio.run() 里：连接池里的数据库连接属于创建它的事件循环，
    换一个事件循环再用会报 "attached to a different loop"（开发文档第 11 节）。
    """
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def check(label: str, response: httpx.Response, expected_status: int, show: bool = True) -> httpx.Response:
    """检查状态码是不是预期的那个。show=False 时不打印响应内容（内容太长时用）。返回响应本身，方便接着取数据。"""
    ok = response.status_code == expected_status
    results.append(ok)
    body = response.text[:200] if show else ""
    print(f"{'PASS' if ok else 'FAIL'}  {label}: {response.status_code} {body}")
    return response


def verify(label: str, condition, extra="") -> None:
    """检查一个条件是否成立。extra 是失败时帮助排查的附加信息（比如实际值）。"""
    ok = bool(condition)
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {label} {extra}")


async def q(sql: str, **params) -> list:
    """只读查询，返回所有行。用 :name 写参数，例如 q("SELECT … WHERE id = :id", id=5)。"""
    async with engine.connect() as conn:
        return (await conn.execute(text(sql), params)).all()


async def x(sql: str, **params):
    """执行一条会改数据的语句，自己开事务、执行完立即提交。"""
    async with engine.begin() as conn:
        return await conn.execute(text(sql), params)


async def login(c: httpx.AsyncClient, email: str, password: str) -> dict:
    """登录并返回请求头 {"Authorization": "Bearer <令牌>"}，之后的请求带上它就是这个用户。"""
    r = await c.post("/api/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def traveler(name: str, passport: str, dob: str = "1990-01-01") -> dict:
    """下单请求体里的一位旅客。"""
    return {"full_name": name, "passport_no": passport, "date_of_birth": dob}


async def delete_bookings(booking_ids) -> None:
    """清理测试订单：还有效的先用存储过程取消（触发器归还座位和名额），再删掉订单和它在各表里的行。

    删除顺序：先删引用订单的子表（付款、旅客关联、三种明细），最后删订单本身，否则外键会拒绝。
    """
    ids = sorted(set(booking_ids))
    for booking_id in ids:
        status = (await q("SELECT status FROM bookings WHERE booking_id = :b", b=booking_id))[0][0]
        if status in ("pending", "confirmed"):
            await x("CALL sp_cancel_booking(:b, 0, TRUE)", b=booking_id)
    if not ids:
        return
    # 把编号列表变成 IN (:b0, :b1, …) 的参数形式，值仍然通过参数传，不拼进 SQL
    params = {f"b{i}": v for i, v in enumerate(ids)}
    placeholders = ", ".join(f":b{i}" for i in range(len(ids)))
    for table in ("payments", "booking_travelers", "flight_bookings", "hotel_bookings", "package_bookings", "bookings"):
        await x(f"DELETE FROM {table} WHERE booking_id IN ({placeholders})", **params)


async def bookings_of_test_travelers(passport_prefix: str) -> list[int]:
    """找出带有测试旅客（护照号以 passport_prefix 开头）的订单编号——测试订单只靠这个标记识别。"""
    rows = await q("""SELECT DISTINCT bt.booking_id FROM booking_travelers bt
                        JOIN travelers t ON t.traveler_id = bt.traveler_id
                       WHERE t.passport_no LIKE :p""", p=passport_prefix + "%")
    return [r[0] for r in rows]


async def abort(reason: str) -> None:
    """测试开始前发现标记数据已经存在（多半是上次测试中途被打断留下的）：不跑，以退出码 2 结束。
    手动确认那些数据是测试残留后删掉，再重跑。"""
    print(f"ABORT: {reason}")
    await engine.dispose()
    sys.exit(2)


async def finish() -> None:
    """测试结束：关掉连接池，打印汇总；有任何一项失败，进程以退出码 1 结束。"""
    await engine.dispose()
    passed = sum(results)
    print(f"\n{passed}/{len(results)} passed")
    if passed != len(results):
        sys.exit(1)
