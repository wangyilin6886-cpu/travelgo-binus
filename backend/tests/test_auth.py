# =====================================================================
# tests/test_auth.py —— 注册、登录、/me、修改资料、修改密码、停用账号
#
# 运行：.venv\Scripts\python -m tests.test_auth
# 测试数据：两个专用邮箱 zz-auth-test@example.com、zz-auth-role@example.com，结束时删除。
# =====================================================================

import asyncio

from tests.helpers import ADMIN, ANDI, abort, check, client, finish, q, verify, x

EMAIL = "zz-auth-test@example.com"
ROLE_EMAIL = "zz-auth-role@example.com"


async def main():
    if (await q("SELECT COUNT(*) FROM users WHERE email IN (:a, :b)", a=EMAIL, b=ROLE_EMAIL))[0][0]:
        await abort("test users already exist")
    users_before = (await q("SELECT COUNT(*) FROM users"))[0][0]
    try:
        async with client() as c:
            new = {"email": EMAIL, "password": "Secret@123", "full_name": "  ZZ Auth Test  ", "phone": None}

            # ---------- 注册 ----------
            r = check("register", await c.post("/api/auth/register", json=new), 201)
            verify("  returns the user, name trimmed, no password",
                   set(r.json()) == {"user_id", "email", "full_name", "phone", "role"} and r.json()["full_name"] == "ZZ Auth Test")
            check("register same email -> 409", await c.post("/api/auth/register", json=new), 409)
            check("password too short -> 422", await c.post("/api/auth/register", json={**new, "email": "zz-x1@example.com", "password": "short"}), 422, False)
            check("bad email -> 422", await c.post("/api/auth/register", json={**new, "email": "not-an-email"}), 422, False)
            # 30 个汉字 = 90 字节，超过 bcrypt 的 72 字节上限：必须是 422，不能变成 500
            check("password over 72 bytes -> 422 (not 500)", await c.post("/api/auth/register", json={**new, "email": "zz-x2@example.com", "password": "密" * 30}), 422, False)
            r = check("register with role=admin", await c.post("/api/auth/register", json={**new, "email": ROLE_EMAIL, "role": "admin"}), 201)
            verify("  role ignored, still customer", r.json().get("role") == "customer")

            # ---------- 登录 ----------
            check("wrong password -> 401", await c.post("/api/auth/login", json={"email": EMAIL, "password": "Wrong@123"}), 401)
            check("unknown email -> 401", await c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "Wrong@123"}), 401)
            r = check("login", await c.post("/api/auth/login", json={"email": EMAIL, "password": "Secret@123"}), 200, False)
            verify("  token + user", r.json()["token_type"] == "bearer" and r.json()["user"]["email"] == EMAIL)
            token = {"Authorization": f"Bearer {r.json()['access_token']}"}

            # ---------- /me、资料、密码 ----------
            check("me without token -> 401", await c.get("/api/auth/me"), 401)
            check("me", await c.get("/api/auth/me", headers=token), 200)
            r = check("update profile", await c.put("/api/users/me", headers=token, json={"full_name": "ZZ Renamed", "phone": "0812345"}), 200)
            verify("  saved", r.json()["full_name"] == "ZZ Renamed" and r.json()["phone"] == "0812345")
            # 旧密码错误是 400 不是 401：前端 http.js 收到 401 会直接退出登录
            check("change password, wrong old -> 400", await c.put("/api/users/me/password", headers=token, json={"old_password": "Nope@1234", "new_password": "NewSecret@1"}), 400)
            check("change password -> 204", await c.put("/api/users/me/password", headers=token, json={"old_password": "Secret@123", "new_password": "NewSecret@1"}), 204)
            check("login with old password -> 401", await c.post("/api/auth/login", json={"email": EMAIL, "password": "Secret@123"}), 401)
            check("login with new password", await c.post("/api/auth/login", json={"email": EMAIL, "password": "NewSecret@1"}), 200, False)

            # ---------- 停用的账号 ----------
            await x("UPDATE users SET is_active = FALSE WHERE email = :e", e=EMAIL)
            check("login when disabled -> 403", await c.post("/api/auth/login", json={"email": EMAIL, "password": "NewSecret@1"}), 403)
            check("old token when disabled -> 401", await c.get("/api/auth/me", headers=token), 401)

            # ---------- 种子账号 ----------
            check("seed customer login", await c.post("/api/auth/login", json={"email": ANDI[0], "password": ANDI[1]}), 200, False)
            r = check("seed admin login", await c.post("/api/auth/login", json={"email": ADMIN[0], "password": ADMIN[1]}), 200, False)
            verify("  role admin", r.json()["user"]["role"] == "admin")
    finally:
        await x("DELETE FROM users WHERE email IN (:a, :b)", a=EMAIL, b=ROLE_EMAIL)
        verify("database back to original state", (await q("SELECT COUNT(*) FROM users"))[0][0] == users_before)
        await finish()


if __name__ == "__main__":
    asyncio.run(main())
