# =====================================================================
# tests/test_admin_destinations_airlines.py —— 后台：目的地、航空公司的增删改查，以及后台权限
#
# 运行：.venv\Scripts\python -m tests.test_admin_destinations_airlines
# 测试数据（结束时只删除这些）：机场代码 ZZA / ZZB 的城市、二字码 Z8 / Z9 的航司、航班 ZZ0009。
# =====================================================================

import asyncio
from datetime import datetime, timedelta

from tests.helpers import ADMIN, ANDI, abort, check, client, finish, login, q, verify, x

TEST_FLIGHT = "ZZ0009"


async def snapshot():
    """各表行数 + 目的地、航司每一行的内容拼成的字符串：测试后要和测试前完全一样。"""
    return tuple((await q("""SELECT (SELECT COUNT(*) FROM destinations), (SELECT COUNT(*) FROM airlines),
                                    (SELECT COUNT(*) FROM flights), (SELECT COUNT(*) FROM hotels),
                                    (SELECT COUNT(*) FROM tour_packages),
                                    (SELECT GROUP_CONCAT(CONCAT(destination_id, city, airport_code) ORDER BY destination_id) FROM destinations),
                                    (SELECT GROUP_CONCAT(CONCAT(airline_id, name, code) ORDER BY airline_id) FROM airlines)"""))[0])


async def main():
    if (await q("""SELECT (SELECT COUNT(*) FROM destinations WHERE airport_code IN ('ZZA', 'ZZB'))
                        + (SELECT COUNT(*) FROM airlines WHERE code IN ('Z8', 'Z9'))"""))[0][0]:
        await abort("test destinations / airlines already exist")
    before = await snapshot()
    print("snapshot before:", before[:5])
    jakarta_id, jakarta = (await q("SELECT destination_id, city FROM destinations WHERE airport_code = 'CGK'"))[0]
    jakarta_flights = (await q("SELECT COUNT(*) FROM flights WHERE origin_id = :d OR dest_id = :d", d=jakarta_id))[0][0]
    garuda_flights = (await q("SELECT COUNT(*) FROM flights WHERE airline_id = 1"))[0][0]

    try:
        async with client() as c:
            ADM = await login(c, *ADMIN)
            CUS = await login(c, *ANDI)
            body = {"city": "  ZZ Test City ", "country": "Testland", "airport_code": " zza ", "description": "  Test  ", "image_url": None}

            # ---------- 权限：后台总路由上的 require_admin ----------
            check("no token, GET -> 401", await c.get("/api/admin/destinations"), 401)
            check("no token, POST -> 401", await c.post("/api/admin/destinations", json=body), 401)
            check("customer, GET -> 403", await c.get("/api/admin/destinations", headers=CUS), 403)
            check("customer, DELETE -> 403", await c.delete(f"/api/admin/destinations/{jakarta_id}", headers=CUS), 403)
            check("customer, GET airlines -> 403", await c.get("/api/admin/airlines", headers=CUS), 403)
            check("customer, PUT airline -> 403", await c.put("/api/admin/airlines/1", headers=CUS, json={"name": "X", "code": "GA"}), 403)

            # ---------- 目的地 ----------
            r = check("list destinations", await c.get("/api/admin/destinations", headers=ADM), 200, False)
            ids = [d["destination_id"] for d in r.json()]
            verify("  all rows, by id, contract fields", len(ids) == before[0] and ids == sorted(ids)
                   and set(r.json()[0]) == {"destination_id", "city", "country", "airport_code", "description", "image_url"})

            r = check("create destination", await c.post("/api/admin/destinations", headers=ADM, json=body), 201)
            new = r.json()
            did = new.get("destination_id")
            verify("  trimmed, code upper-cased, id assigned",
                   new.get("city") == "ZZ Test City" and new.get("airport_code") == "ZZA" and new.get("description") == "Test" and isinstance(did, int))
            verify("  public /api/destinations sees it", any(d["destination_id"] == did for d in (await c.get("/api/destinations")).json()))

            r = check("airport code taken -> 409", await c.post("/api/admin/destinations", headers=ADM, json={**body, "airport_code": "cgk"}), 409)
            verify("  message names the city", r.json().get("detail") == f"Airport code CGK is already used by {jakarta}")
            check("code 'AB' -> 422", await c.post("/api/admin/destinations", headers=ADM, json={**body, "airport_code": "AB"}), 422, False)
            check("code 'A1B' -> 422", await c.post("/api/admin/destinations", headers=ADM, json={**body, "airport_code": "A1B"}), 422, False)
            check("blank city -> 422", await c.post("/api/admin/destinations", headers=ADM, json={**body, "city": "   "}), 422, False)
            check("missing country -> 422", await c.post("/api/admin/destinations", headers=ADM, json={k: v for k, v in body.items() if k != "country"}), 422, False)

            check("update keeping its own code -> 200", await c.put(f"/api/admin/destinations/{did}", headers=ADM, json={**body, "description": "Changed"}), 200)
            check("update city + code", await c.put(f"/api/admin/destinations/{did}", headers=ADM, json={**body, "city": "ZZ Renamed", "airport_code": "zzb", "description": None}), 200)
            row = (await q("SELECT city, airport_code, description FROM destinations WHERE destination_id = :d", d=did))[0]
            verify("  saved in the database", tuple(row) == ("ZZ Renamed", "ZZB", None), tuple(row))
            check("update to another city's code -> 409", await c.put(f"/api/admin/destinations/{did}", headers=ADM, json={**body, "airport_code": "CGK"}), 409)
            check("update missing id -> 404", await c.put("/api/admin/destinations/999999", headers=ADM, json=body), 404)

            r = check("delete Jakarta (in use) -> 409", await c.delete(f"/api/admin/destinations/{jakarta_id}", headers=ADM), 409)
            verify("  message counts what uses it", r.json().get("detail", "").startswith(f"Cannot delete {jakarta}: it is used by {jakarta_flights} flights"), r.json())

            # ---------- 航空公司 ----------
            r = check("list airlines", await c.get("/api/admin/airlines", headers=ADM), 200, False)
            airlines = r.json()
            garuda = next(a for a in airlines if a["code"] == "GA")
            verify("  flight_count for GA", garuda["flight_count"] == garuda_flights, f"{garuda['flight_count']} vs {garuda_flights}")
            verify("  by code, contract fields", [a["code"] for a in airlines] == sorted(a["code"] for a in airlines)
                   and set(airlines[0]) == {"airline_id", "name", "code", "flight_count"})

            r = check("create airline", await c.post("/api/admin/airlines", headers=ADM, json={"name": " ZZ Test Air ", "code": "z9"}), 201)
            aid = r.json().get("airline_id")
            verify("  trimmed + upper-cased", r.json().get("name") == "ZZ Test Air" and r.json().get("code") == "Z9")
            r = check("code GA taken -> 409", await c.post("/api/admin/airlines", headers=ADM, json={"name": "X", "code": "ga"}), 409)
            verify("  message names the airline", r.json().get("detail") == "Airline code GA is already used by Garuda Indonesia")
            check("code 'G' -> 422", await c.post("/api/admin/airlines", headers=ADM, json={"name": "X", "code": "G"}), 422, False)
            check("code 'GA1' -> 422", await c.post("/api/admin/airlines", headers=ADM, json={"name": "X", "code": "GA1"}), 422, False)
            check("update airline", await c.put(f"/api/admin/airlines/{aid}", headers=ADM, json={"name": "ZZ Air 2", "code": "Z8"}), 200)
            check("update to JT -> 409", await c.put(f"/api/admin/airlines/{aid}", headers=ADM, json={"name": "ZZ Air 2", "code": "JT"}), 409)
            check("update missing airline -> 404", await c.put("/api/admin/airlines/999999", headers=ADM, json={"name": "X", "code": "Z7"}), 404)
            check("delete Garuda (has flights) -> 409", await c.delete("/api/admin/airlines/1", headers=ADM), 409)

            # ---------- 一班引用了新城市和新航司的航班：两者都删不掉 ----------
            dep = (datetime.now() + timedelta(days=20)).replace(hour=9, minute=0, second=0, microsecond=0)
            await x("""INSERT INTO flights (airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats)
                       VALUES (:a, :no, :o, :d, :dep, :arr, 1000000, 10)""",
                    a=aid, no=TEST_FLIGHT, o=did, d=jakarta_id, dep=dep, arr=dep + timedelta(hours=2))
            airlines = (await c.get("/api/admin/airlines", headers=ADM)).json()
            verify("  new airline: flight_count 1", next(a for a in airlines if a["airline_id"] == aid)["flight_count"] == 1)
            r = check("delete airline with 1 flight -> 409", await c.delete(f"/api/admin/airlines/{aid}", headers=ADM), 409)
            verify("  singular wording", r.json().get("detail") == "Cannot delete ZZ Air 2: it is used by 1 flight", r.json())
            r = check("delete city with 1 flight -> 409", await c.delete(f"/api/admin/destinations/{did}", headers=ADM), 409)
            verify("  wording", r.json().get("detail") == "Cannot delete ZZ Renamed: it is used by 1 flight", r.json())
            await x("DELETE FROM flights WHERE flight_no = :no", no=TEST_FLIGHT)

            check("delete airline -> 204", await c.delete(f"/api/admin/airlines/{aid}", headers=ADM), 204)
            check("delete it again -> 404", await c.delete(f"/api/admin/airlines/{aid}", headers=ADM), 404)
            check("delete city -> 204", await c.delete(f"/api/admin/destinations/{did}", headers=ADM), 204)
            check("delete it again -> 404", await c.delete(f"/api/admin/destinations/{did}", headers=ADM), 404)
    finally:
        await x("DELETE FROM flights WHERE flight_no = :no", no=TEST_FLIGHT)
        await x("DELETE FROM airlines WHERE code IN ('Z8', 'Z9')")
        await x("DELETE FROM destinations WHERE airport_code IN ('ZZA', 'ZZB')")
        after = await snapshot()
        print("snapshot after: ", after[:5])
        verify("database back to original state", after == before)
        await finish()


if __name__ == "__main__":
    asyncio.run(main())
