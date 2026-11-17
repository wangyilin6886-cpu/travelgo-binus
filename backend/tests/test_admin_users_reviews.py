# =====================================================================
# tests/test_admin_users_reviews.py —— 后台：用户管理（列表、详情、停用 / 启用）和评价管理（列表、删除）
#
# 运行：.venv\Scripts\python -m tests.test_admin_users_reviews
# 测试数据（结束时只删除这些）：用户 zz-users-test@example.com；Andi 对套餐 3 的评价
#   （种子数据故意没给 Andi 的已完成订单 9 写评价，留给测试和演示用，开始前确认它不存在）。
# =====================================================================

import asyncio

from tests.helpers import ADMIN, ANDI, CUSTOMER_PASSWORD, abort, check, client, finish, login, q, verify, x

TEST_EMAIL = "zz-users-test@example.com"


async def snapshot():
    return tuple((await q("""SELECT (SELECT COUNT(*) FROM users), (SELECT GROUP_CONCAT(is_active ORDER BY user_id) FROM users),
                                    (SELECT COUNT(*) FROM reviews), (SELECT GROUP_CONCAT(review_id ORDER BY review_id) FROM reviews),
                                    (SELECT avg_rating FROM v_package_stats WHERE package_id = 3)"""))[0])


async def main():
    if (await q("SELECT COUNT(*) FROM users WHERE email = :e", e=TEST_EMAIL))[0][0]:
        await abort("test user already exists")
    if (await q("SELECT COUNT(*) FROM reviews WHERE user_id = 2 AND package_id = 3"))[0][0]:
        await abort("Andi has already reviewed package 3")
    before = await snapshot()
    print("snapshot before:", before)
    try:
        async with client() as c:
            ADM = await login(c, *ADMIN)
            CUS = await login(c, *ANDI)
            admin_id = (await c.get("/api/auth/me", headers=ADM)).json()["user_id"]

            # =================== 用户管理 ===================
            print("\n==== users ====")
            check("customer lists users -> 403", await c.get("/api/admin/users", headers=CUS), 403)
            check("customer changes a status -> 403", await c.patch("/api/admin/users/3/status", headers=CUS, json={"is_active": False}), 403)
            r = check("list users", await c.get("/api/admin/users", headers=ADM), 200, False)
            page = r.json()
            ids = [u["user_id"] for u in page["items"]]
            verify("  total, by id, contract fields", page["total"] == before[0] and ids == sorted(ids) and set(page["items"][0])
                   == {"user_id", "full_name", "email", "phone", "role", "is_active", "created_at", "booking_count"})
            andi = next(u for u in page["items"] if u["email"] == ANDI[0])
            expected = (await q("SELECT COUNT(*) FROM bookings WHERE user_id = :u", u=andi["user_id"]))[0][0]
            verify("  booking_count = SQL", andi["booking_count"] == expected, f"{andi['booking_count']} vs {expected}")
            verify("  no password hash in the output", "password" not in r.text)
            no_bookings = (await q("SELECT COUNT(*) FROM users u WHERE NOT EXISTS (SELECT 1 FROM bookings b WHERE b.user_id = u.user_id)"))[0][0]
            verify("  users without bookings show 0", sum(1 for u in page["items"] if u["booking_count"] == 0) == no_bookings)
            r = check("q=ANDI (case-insensitive)", await c.get("/api/admin/users?q=ANDI", headers=ADM), 200, False)
            verify("  one match", r.json()["total"] == 1 and r.json()["items"][0]["full_name"] == "Andi Wijaya")
            expected = (await q("SELECT COUNT(*) FROM users WHERE email LIKE '%@example.com%' OR full_name LIKE '%@example.com%'"))[0][0]
            verify("  q searches emails too", (await c.get("/api/admin/users?q=@example.com", headers=ADM)).json()["total"] == expected)
            verify("  q=% is literal", (await c.get("/api/admin/users", params={"q": "%"}, headers=ADM)).json()["total"] == 0)
            r = await c.get("/api/admin/users?size=5&page=2", headers=ADM)
            verify("  paging: page 2 of size 5", r.json()["page"] == 2 and len(r.json()["items"]) == 5 and r.json()["items"][0]["user_id"] == ids[5])

            r = check("Andi's detail", await c.get(f"/api/admin/users/{andi['user_id']}", headers=ADM), 200, False)
            bookings = r.json()["bookings"]
            created = [b["created_at"] for b in bookings]
            verify("  all bookings, newest first", len(bookings) == andi["booking_count"] and created == sorted(created, reverse=True)
                   and set(bookings[0]) == {"booking_id", "booking_code", "created_at", "status", "total_amount"})
            check("user 999999 -> 404", await c.get("/api/admin/users/999999", headers=ADM), 404)

            # 停用一个新注册的客户：他手里的令牌马上失效，也登录不了
            check("register a test customer", await c.post("/api/auth/register", json={"email": TEST_EMAIL, "password": CUSTOMER_PASSWORD, "full_name": "ZZ Users Test"}), 201, False)
            uid = (await q("SELECT user_id FROM users WHERE email = :e", e=TEST_EMAIL))[0][0]
            token = await login(c, TEST_EMAIL, CUSTOMER_PASSWORD)
            check("  their token works", await c.get("/api/auth/me", headers=token), 200, False)
            check("deactivate them -> 204", await c.patch(f"/api/admin/users/{uid}/status", headers=ADM, json={"is_active": False}), 204)
            verify("  saved", (await q("SELECT is_active FROM users WHERE user_id = :u", u=uid))[0][0] == 0)
            check("  their old token -> 401", await c.get("/api/auth/me", headers=token), 401)
            check("  logging in -> 403", await c.post("/api/auth/login", json={"email": TEST_EMAIL, "password": CUSTOMER_PASSWORD}), 403)
            check("activate again -> 204", await c.patch(f"/api/admin/users/{uid}/status", headers=ADM, json={"is_active": True}), 204)
            check("  logging in works again", await c.post("/api/auth/login", json={"email": TEST_EMAIL, "password": CUSTOMER_PASSWORD}), 200, False)
            r = check("admin deactivates themselves -> 400", await c.patch(f"/api/admin/users/{admin_id}/status", headers=ADM, json={"is_active": False}), 400)
            verify("  message", r.json().get("detail") == "You cannot deactivate your own account")
            check("admin 'activates' themselves (no change) -> 204", await c.patch(f"/api/admin/users/{admin_id}/status", headers=ADM, json={"is_active": True}), 204)
            check("  admin still logged in", await c.get("/api/admin/users?size=1", headers=ADM), 200, False)
            check("status of user 999999 -> 404", await c.patch("/api/admin/users/999999/status", headers=ADM, json={"is_active": False}), 404)
            check("status with an empty body -> 422", await c.patch(f"/api/admin/users/{uid}/status", headers=ADM, json={}), 422, False)

            # =================== 评价管理 ===================
            print("\n==== reviews ====")
            check("customer lists reviews -> 403", await c.get("/api/admin/reviews", headers=CUS), 403)
            check("customer deletes a review -> 403", await c.delete("/api/admin/reviews/1", headers=CUS), 403)
            r = check("list reviews", await c.get("/api/admin/reviews", headers=ADM), 200, False)
            items = r.json()["items"]
            created = [i["created_at"] for i in items]
            verify("  total, newest first, contract fields", r.json()["total"] == before[2] and created == sorted(created, reverse=True)
                   and set(items[0]) == {"review_id", "package_id", "package_title", "user_id", "full_name", "rating", "comment", "created_at"})
            title, name = (await q("""SELECT p.title, u.full_name FROM reviews r JOIN tour_packages p ON p.package_id = r.package_id
                                        JOIN users u ON u.user_id = r.user_id WHERE r.review_id = :r""", r=items[0]["review_id"]))[0]
            verify("  package title and customer name joined in", (items[0]["package_title"], items[0]["full_name"]) == (title, name))
            for label, url, sql in (("package_id=2", "/api/admin/reviews?package_id=2", "SELECT COUNT(*) FROM reviews WHERE package_id = 2"),
                                    ("rating=5", "/api/admin/reviews?rating=5", "SELECT COUNT(*) FROM reviews WHERE rating = 5"),
                                    ("package_id=2&rating=5", "/api/admin/reviews?package_id=2&rating=5",
                                     "SELECT COUNT(*) FROM reviews WHERE package_id = 2 AND rating = 5")):
                r = check(f"filter {label}", await c.get(url, headers=ADM), 200, False)
                expected = (await q(sql))[0][0]
                verify(f"  total = SQL ({expected})", r.json()["total"] == expected > 0)
            check("rating=6 -> 422", await c.get("/api/admin/reviews?rating=6", headers=ADM), 422, False)

            # Andi 写一条评价 → 管理员删掉 → 套餐平均分跟着变回去 → Andi 可以重新评价
            r = check("Andi reviews package 3", await c.post("/api/reviews", headers=CUS, json={"package_id": 3, "rating": 1, "comment": "ZZ test review"}), 201)
            rid = r.json().get("review_id")
            newest = (await c.get("/api/admin/reviews", headers=ADM)).json()["items"][0]
            verify("  first in the admin list", newest["review_id"] == rid and newest["comment"] == "ZZ test review")
            with_review = (await q("SELECT avg_rating FROM v_package_stats WHERE package_id = 3"))[0][0]
            check("admin deletes it -> 204", await c.delete(f"/api/admin/reviews/{rid}", headers=ADM), 204)
            after_delete = (await q("SELECT avg_rating FROM v_package_stats WHERE package_id = 3"))[0][0]
            verify("  the view recalculates the package average", after_delete == before[4] and with_review != after_delete, f"{with_review} -> {after_delete}")
            check("delete it again -> 404", await c.delete(f"/api/admin/reviews/{rid}", headers=ADM), 404)
            check("Andi can review again after the deletion", await c.post("/api/reviews", headers=CUS, json={"package_id": 3, "rating": 4}), 201, False)
    finally:
        await x("DELETE FROM reviews WHERE user_id = 2 AND package_id = 3")
        await x("DELETE FROM users WHERE email = :e", e=TEST_EMAIL)
        after = await snapshot()
        print("\nsnapshot after: ", after)
        verify("database back to original state", after == before)
        await finish()


if __name__ == "__main__":
    asyncio.run(main())
