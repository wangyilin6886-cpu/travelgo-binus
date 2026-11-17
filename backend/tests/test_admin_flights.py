# =====================================================================
# tests/test_admin_flights.py —— 后台：航班列表筛选、新增、修改（触发器调整剩余座位）、停用、删除
#
# 运行：.venv\Scripts\python -m tests.test_admin_flights
# 测试数据（结束时只删除这些）：航班 GA9901 / GA9902 / GA9903，护照号以 ZZTF 开头的旅客和他们的订单。
# =====================================================================

import asyncio
from datetime import datetime, timedelta

from tests.helpers import (ADMIN, ANDI, abort, bookings_of_test_travelers, check, client, delete_bookings, finish,
                           login, q, traveler, verify, x)

PREFIX = "ZZTF"
FIELDS = {"flight_id", "airline_id", "airline_code", "flight_no", "origin_id", "dest_id", "origin", "destination",
          "depart_time", "arrive_time", "price", "total_seats", "available_seats", "seats_sold", "is_active"}


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


async def snapshot():
    return tuple((await q("""SELECT (SELECT COUNT(*) FROM flights), (SELECT SUM(available_seats) FROM flights),
                                    (SELECT SUM(total_seats) FROM flights), (SELECT SUM(is_active) FROM flights),
                                    (SELECT COUNT(*) FROM bookings), (SELECT COUNT(*) FROM travelers),
                                    (SELECT COUNT(*) FROM booking_travelers), (SELECT COUNT(*) FROM flight_bookings),
                                    (SELECT COUNT(*) FROM payments)"""))[0])


async def main():
    if (await q("""SELECT (SELECT COUNT(*) FROM flights WHERE flight_no IN ('GA9901', 'GA9902', 'GA9903'))
                        + (SELECT COUNT(*) FROM travelers WHERE passport_no LIKE :p)""", p=PREFIX + "%"))[0][0]:
        await abort("test flights / travelers already exist")
    before = await snapshot()
    print("snapshot before:", before)

    d1 = (datetime.now() + timedelta(days=40)).replace(hour=8, minute=0, second=0, microsecond=0)
    d2 = d1 + timedelta(days=1)
    f1 = {"airline_id": 1, "flight_no": "GA9901", "origin_id": 1, "dest_id": 2,
          "depart_time": iso(d1), "arrive_time": iso(d1 + timedelta(hours=7)), "price": 1500000, "total_seats": 10}
    f2 = {**f1, "flight_no": " ga9902 ", "depart_time": iso(d2), "arrive_time": iso(d2 + timedelta(hours=7))}

    try:
        async with client() as c:
            ADM = await login(c, *ADMIN)
            CUS = await login(c, *ANDI)

            # ---------- 权限 ----------
            check("no token, list -> 401", await c.get("/api/admin/flights"), 401)
            check("customer, list -> 403", await c.get("/api/admin/flights", headers=CUS), 403)
            check("customer, PATCH status -> 403", await c.patch("/api/admin/flights/20/status", headers=CUS, json={"is_active": False}), 403)
            check("customer, POST -> 403", await c.post("/api/admin/flights", headers=CUS, json=f1), 403)

            # ---------- 列表和筛选 ----------
            r = check("list, page 1", await c.get("/api/admin/flights", headers=ADM), 200, False)
            page = r.json()
            items = page["items"]
            verify("  total, 20 per page", page["total"] == before[0] and len(items) == 20 and page["page"] == 1 and page["size"] == 20)
            verify("  contract fields", set(items[0]) == FIELDS, sorted(set(items[0]) ^ FIELDS))
            verify("  earliest departure first", [i["depart_time"] for i in items] == sorted(i["depart_time"] for i in items))
            verify("  seats_sold = total - available", all(i["seats_sold"] == i["total_seats"] - i["available_seats"] for i in items))
            page2 = (await c.get("/api/admin/flights?page=2", headers=ADM)).json()
            verify("  page 2 has different flights", page2["items"] and not {i["flight_id"] for i in items} & {i["flight_id"] for i in page2["items"]})

            for label, url, sql in (
                ("flight_no=ga8 (lowercase, fuzzy)", "/api/admin/flights?flight_no=ga8", "SELECT COUNT(*) FROM flights WHERE flight_no LIKE '%GA8%'"),
                ("airline_id=2", "/api/admin/flights?airline_id=2", "SELECT COUNT(*) FROM flights WHERE airline_id = 2"),
                ("date=2026-11-05", "/api/admin/flights?date=2026-11-05", "SELECT COUNT(*) FROM flights WHERE DATE(depart_time) = '2026-11-05'"),
            ):
                r = check(f"filter {label}", await c.get(url, headers=ADM), 200, False)
                expected = (await q(sql))[0][0]
                verify(f"  total = SQL ({expected})", r.json()["total"] == expected > 0, r.json()["total"])
            r = await c.get("/api/admin/flights", params={"flight_no": "%"}, headers=ADM)
            verify("  flight_no=% is literal, not a wildcard", r.json()["total"] == 0)
            check("bad date -> 422", await c.get("/api/admin/flights?date=05/11/2026", headers=ADM), 422, False)
            check("size 101 -> 422", await c.get("/api/admin/flights?size=101", headers=ADM), 422, False)

            # ---------- 新增 ----------
            r = check("create GA9901", await c.post("/api/admin/flights", headers=ADM, json=f1), 201)
            n1 = r.json()
            id1 = n1.get("flight_id")
            verify("  trigger set available = total, codes joined in",
                   n1.get("available_seats") == 10 and n1.get("seats_sold") == 0 and n1.get("origin") == "CGK"
                   and n1.get("destination") == "NRT" and n1.get("airline_code") == "GA" and set(n1) == FIELDS)
            r = check("create ' ga9902 '", await c.post("/api/admin/flights", headers=ADM, json=f2), 201)
            id2 = r.json().get("flight_id")
            verify("  flight number normalised", r.json().get("flight_no") == "GA9902")

            r = check("same number + time -> 409", await c.post("/api/admin/flights", headers=ADM, json=f1), 409)
            verify("  message", r.json().get("detail") == f"Flight GA9901 already departs at {d1:%Y-%m-%d %H:%M}")
            r = check("JT number on a Garuda flight -> 400", await c.post("/api/admin/flights", headers=ADM, json={**f1, "flight_no": "JT9901"}), 400)
            verify("  message", r.json().get("detail") == "Flight number must start with the airline code GA")
            past = datetime.now() - timedelta(days=1)
            check("departure in the past -> 400", await c.post("/api/admin/flights", headers=ADM, json={**f1, "depart_time": iso(past), "arrive_time": iso(past + timedelta(hours=2))}), 400)
            # 下面两条交给数据库的 CHECK 约束检查，core/errors.py 把 3819 翻译成 400 + 对应的提示
            r = check("arrival before departure -> 400 (CHECK)", await c.post("/api/admin/flights", headers=ADM, json={**f1, "flight_no": "GA9903", "arrive_time": iso(d1 - timedelta(hours=1))}), 400)
            verify("  CHECK message", r.json().get("detail") == "Arrival must be after departure", r.json())
            r = check("origin = destination -> 400 (CHECK)", await c.post("/api/admin/flights", headers=ADM, json={**f1, "flight_no": "GA9903", "dest_id": 1}), 400)
            verify("  CHECK message", r.json().get("detail") == "Origin and destination must be different", r.json())
            check("airline 999 -> 400", await c.post("/api/admin/flights", headers=ADM, json={**f1, "airline_id": 999}), 400)
            r = check("origin 999 -> 400 (foreign key)", await c.post("/api/admin/flights", headers=ADM, json={**f1, "flight_no": "GA9903", "origin_id": 999}), 400)
            verify("  FK message, errno 1216", r.json().get("detail") == "A referenced record does not exist" and r.json().get("mysql_errno") == 1216, r.json())
            check("price 0 -> 422", await c.post("/api/admin/flights", headers=ADM, json={**f1, "price": 0}), 422, False)
            check("price with 13 digits -> 422", await c.post("/api/admin/flights", headers=ADM, json={**f1, "price": 1234567890123}), 422, False)
            check("price with 3 decimals -> 422", await c.post("/api/admin/flights", headers=ADM, json={**f1, "price": 100.123}), 422, False)
            check("0 seats -> 422", await c.post("/api/admin/flights", headers=ADM, json={**f1, "total_seats": 0}), 422, False)
            check("901 seats -> 422", await c.post("/api/admin/flights", headers=ADM, json={**f1, "total_seats": 901}), 422, False)
            check("time with a timezone -> 422", await c.post("/api/admin/flights", headers=ADM, json={**f1, "depart_time": iso(d1) + "Z"}), 422, False)
            check("flight number GA12345 -> 422", await c.post("/api/admin/flights", headers=ADM, json={**f1, "flight_no": "GA12345"}), 422, False)
            verify("  no failed attempt left a row", (await q("SELECT COUNT(*) FROM flights WHERE flight_no = 'GA9903'"))[0][0] == 0)

            # ---------- 卖出 2 座以后改总座位 ----------
            check("customer books 2 seats on GA9901", await c.post("/api/bookings", headers=CUS, json={
                "flights": [{"flight_id": id1}], "travelers": [traveler("ZZ One", PREFIX + "01"), traveler("ZZ Two", PREFIX + "02")]}), 201, False)
            row = (await c.get("/api/admin/flights?flight_no=GA9901", headers=ADM)).json()["items"][0]
            verify("  admin list: sold 2, available 8", row["seats_sold"] == 2 and row["available_seats"] == 8, row)
            r = check("total seats 1 (< 2 sold) -> 400 (CHECK)", await c.put(f"/api/admin/flights/{id1}", headers=ADM, json={**f1, "total_seats": 1}), 400)
            verify("  CHECK message", r.json().get("detail") == "Total seats cannot be lower than the seats already sold", r.json())
            r = check("total seats 12 + new price", await c.put(f"/api/admin/flights/{id1}", headers=ADM, json={**f1, "total_seats": 12, "price": 1600000}), 200)
            verify("  trigger: available 10, still 2 sold, price saved",
                   r.json().get("available_seats") == 10 and r.json().get("seats_sold") == 2 and r.json().get("price") == 1600000.0, r.json())
            check("rename onto GA9902's number and time -> 409", await c.put(f"/api/admin/flights/{id1}", headers=ADM,
                  json={**f1, "flight_no": "GA9902", "depart_time": iso(d2), "arrive_time": iso(d2 + timedelta(hours=7))}), 409)
            check("save unchanged values (own row excluded) -> 200", await c.put(f"/api/admin/flights/{id1}", headers=ADM, json={**f1, "total_seats": 12, "price": 1600000}), 200, False)
            check("update missing flight -> 404", await c.put("/api/admin/flights/999999", headers=ADM, json=f1), 404)

            # ---------- 停用 / 启用 ----------
            search = f"/api/flights/search?origin_id=1&dest_id=2&date={d1:%Y-%m-%d}&passengers=1"
            check("deactivate GA9901 -> 204", await c.patch(f"/api/admin/flights/{id1}/status", headers=ADM, json={"is_active": False}), 204)
            verify("  saved", (await q("SELECT is_active FROM flights WHERE flight_id = :f", f=id1))[0][0] == 0)
            verify("  hidden from public search", all(f["flight_id"] != id1 for f in (await c.get(search)).json()))
            check("booking a deactivated flight -> 409", await c.post("/api/bookings", headers=CUS, json={
                "flights": [{"flight_id": id1}], "travelers": [traveler("ZZ Three", PREFIX + "03")]}), 409)
            check("activate again -> 204", await c.patch(f"/api/admin/flights/{id1}/status", headers=ADM, json={"is_active": True}), 204)
            verify("  back in public search", any(f["flight_id"] == id1 for f in (await c.get(search)).json()))
            check("status of missing flight -> 404", await c.patch("/api/admin/flights/999999/status", headers=ADM, json={"is_active": False}), 404)
            check("status with a bad body -> 422", await c.patch(f"/api/admin/flights/{id1}/status", headers=ADM, json={"is_active": "maybe"}), 422, False)

            # ---------- 删除 ----------
            r = check("delete GA9901 (booked) -> 409", await c.delete(f"/api/admin/flights/{id1}", headers=ADM), 409)
            verify("  message", r.json().get("detail") == "Cannot delete flight GA9901: it is used by 1 booking; deactivate it instead", r.json())
            check("delete seed flight 20 -> 409", await c.delete("/api/admin/flights/20", headers=ADM), 409)
            check("delete GA9902 (never booked) -> 204", await c.delete(f"/api/admin/flights/{id2}", headers=ADM), 204)
            check("delete it again -> 404", await c.delete(f"/api/admin/flights/{id2}", headers=ADM), 404)
    finally:
        await delete_bookings(await bookings_of_test_travelers(PREFIX))
        await x("DELETE FROM travelers WHERE passport_no LIKE :p", p=PREFIX + "%")
        await x("DELETE FROM flights WHERE flight_no IN ('GA9901', 'GA9902', 'GA9903')")
        after = await snapshot()
        print("snapshot after: ", after)
        verify("database back to original state", after == before)
        await finish()


if __name__ == "__main__":
    asyncio.run(main())
