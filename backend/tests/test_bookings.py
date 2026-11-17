# =====================================================================
# tests/test_bookings.py —— 客户的订单：下单、付款、详情、我的订单、取消、并发抢座、写评价
#
# 运行：.venv\Scripts\python -m tests.test_bookings
#
# 测试数据（结束时只删除这些）：
#   航班 ZZ0004（4 座）、ZZ0002（2 座）：测「座位不够」和「两人抢最后 2 座」
#   酒店 ZZ Bookings Test Hotel + 房型 ZZ Single（只有 1 间）：测「住不下」和「两人抢最后 1 间」
#   旅客护照号以 ZZTB 开头：测试订单只靠这个标记识别
#   一条评价：测试结束时按编号删除
# 主要那一单（机票 + 酒店）用种子里的航班和房型，日期从数据库挑「以后的」，金额按数据库里的价格算。
# =====================================================================

import asyncio
from datetime import date, datetime, timedelta

from tests.helpers import (ANDI, CUSTOMER_PASSWORD, ADMIN, abort, bookings_of_test_travelers, check, client,
                           delete_bookings, finish, login, q, traveler, verify, x)

PREFIX = "ZZTB"   # 测试旅客的护照号前缀
HOTEL = "ZZ Bookings Test Hotel"


def T(name: str, n: str, dob: str = "1990-01-01") -> dict:
    """测试旅客：护照号 = 前缀 + 编号，如 ZZTB001。"""
    return traveler(name, f"{PREFIX}{n}", dob)


async def snapshot(flight_id: int):
    return tuple((await q("""SELECT (SELECT available_seats FROM flights WHERE flight_id = :f),
                                    (SELECT COUNT(*) FROM bookings), (SELECT COUNT(*) FROM travelers),
                                    (SELECT COUNT(*) FROM payments), (SELECT COUNT(*) FROM reviews),
                                    (SELECT COUNT(*) FROM booking_travelers),
                                    (SELECT SUM(available_slots) FROM package_schedules),
                                    (SELECT SUM(available_seats) FROM flights)""", f=flight_id))[0])


async def free_stay(room_type_id: int, nights: int) -> date:
    """从 60 天后开始找，返回这种房型连住 nights 晚都有空房的入住日期（每次往后挪一周）。"""
    async with client() as c:
        for week in range(10):
            check_in = date.today() + timedelta(days=60 + 7 * week)
            hotel = (await q("SELECT hotel_id FROM room_types WHERE room_type_id = :r", r=room_type_id))[0][0]
            rooms = (await c.get(f"/api/hotels/{hotel}/rooms?check_in={check_in}&check_out={check_in + timedelta(days=nights)}")).json()
            if any(rt["room_type_id"] == room_type_id and rt["rooms_left"] > 0 for rt in rooms):
                return check_in
    raise RuntimeError("no free dates found")


async def main():
    leftovers = (await q("""SELECT (SELECT COUNT(*) FROM flights WHERE flight_no IN ('ZZ0004', 'ZZ0002'))
                                 + (SELECT COUNT(*) FROM hotels WHERE name = :h)
                                 + (SELECT COUNT(*) FROM travelers WHERE passport_no LIKE :p)""", h=HOTEL, p=PREFIX + "%"))[0][0]
    if leftovers:
        await abort("test flights / hotel / travelers already exist")

    # 主要那一单：一班明天以后飞东京、还有 2 个座位的航班 + 新宿酒店的 Deluxe（房型 2）住 5 晚
    flight_id, flight_price = (await q("""SELECT flight_id, price FROM flights
                                           WHERE dest_id = 2 AND depart_time > NOW() + INTERVAL 1 DAY AND is_active AND available_seats >= 2
                                           ORDER BY depart_time LIMIT 1"""))[0]
    room_price = (await q("SELECT price_per_night FROM room_types WHERE room_type_id = 2"))[0][0]
    check_in = await free_stay(2, 5)
    expected_total = float(flight_price * 2 + room_price * 5)

    before = await snapshot(flight_id)
    print("snapshot before:", before)
    review_id = None
    hotel_id = None
    try:
        # ---------- 准备：测试航班、测试酒店 ----------
        depart = (datetime.now() + timedelta(days=10)).replace(hour=9, minute=0, second=0, microsecond=0)
        await x("""INSERT INTO flights (airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats)
                   VALUES (1, 'ZZ0004', 1, 2, :d, :a, 1000000, 4), (1, 'ZZ0002', 1, 2, :d2, :a2, 1000000, 2)""",
                d=depart, a=depart + timedelta(hours=7), d2=depart + timedelta(hours=1), a2=depart + timedelta(hours=8))
        f4, f2 = [r[0] for r in await q("SELECT flight_id FROM flights WHERE flight_no IN ('ZZ0004', 'ZZ0002') ORDER BY flight_no DESC")]
        await x("INSERT INTO hotels (destination_id, name, address, star_rating) VALUES (2, :h, 'Test', 3)", h=HOTEL)
        hotel_id = (await q("SELECT hotel_id FROM hotels WHERE name = :h", h=HOTEL))[0][0]
        await x("INSERT INTO room_types (hotel_id, name, capacity, price_per_night, total_rooms) VALUES (:h, 'ZZ Single', 2, 500000, 1)", h=hotel_id)
        single = (await q("SELECT room_type_id FROM room_types WHERE hotel_id = :h", h=hotel_id))[0][0]
        test_day = date.today() + timedelta(days=20)
        andi_traveler = (await q("SELECT full_name, passport_no, date_of_birth FROM travelers WHERE traveler_id = 1"))[0]
        schedule_id, slots_before = (await q("""SELECT schedule_id, available_slots FROM package_schedules
                                                 WHERE start_date > CURDATE() AND available_slots >= 1 ORDER BY start_date LIMIT 1"""))[0]

        async with client() as c:
            A = await login(c, *ANDI)
            ADM = await login(c, *ADMIN)
            other = (await q("SELECT email FROM users WHERE role = 'customer' AND user_id <> 2 AND is_active ORDER BY user_id LIMIT 1"))[0][0]
            B = await login(c, other, CUSTOMER_PASSWORD)

            andi = traveler(andi_traveler[0], andi_traveler[1], str(andi_traveler[2]))  # 种子里已有的旅客，下单时复用
            main_order = {"flights": [{"flight_id": flight_id}],
                          "hotels": [{"room_type_id": 2, "check_in": str(check_in), "check_out": str(check_in + timedelta(days=5)), "num_rooms": 1}],
                          "travelers": [andi, T("Rina Putri ZZ", "001")]}

            # ---------- 请求格式和业务规则 ----------
            check("no token -> 401", await c.post("/api/bookings", json=main_order), 401)
            check("nothing booked -> 400", await c.post("/api/bookings", headers=A, json={"travelers": [andi]}), 400)
            # 护照号去空格、转大写后相同，算重复
            check("same passport twice -> 400", await c.post("/api/bookings", headers=A, json={**main_order, "travelers": [T("Aa Bb", "009"), traveler("Cc Dd", f" {PREFIX.lower()}009 ")]}), 400)
            check("same flight twice -> 400", await c.post("/api/bookings", headers=A, json={"flights": [{"flight_id": flight_id}] * 2, "travelers": [andi]}), 400)
            check("hotel 0 nights -> 400", await c.post("/api/bookings", headers=A, json={"hotels": [{"room_type_id": 2, "check_in": str(check_in), "check_out": str(check_in), "num_rooms": 1}], "travelers": [andi]}), 400)
            check("3 people in a 2-person room -> 400", await c.post("/api/bookings", headers=A, json={"hotels": [{"room_type_id": single, "check_in": str(test_day), "check_out": str(test_day + timedelta(days=2)), "num_rooms": 1}], "travelers": [T("Aa Bb", "011"), T("Cc Dd", "012"), T("Ee Ff", "013")]}), 400)
            check("birthday in the future -> 422", await c.post("/api/bookings", headers=A, json={**main_order, "travelers": [T("Aa Bb", "014", "2099-01-01")]}), 422, False)
            check("known passport, different name -> 409", await c.post("/api/bookings", headers=A, json={"flights": [{"flight_id": flight_id}], "travelers": [traveler("Someone Else", andi_traveler[1])]}), 409)

            # 5 人订只剩 4 座的航班：触发器拒绝，整单回滚，什么都不留下（旅客表也不能多行）
            snap = await snapshot(flight_id)
            check("5 travelers on a 4-seat flight -> 409", await c.post("/api/bookings", headers=A, json={"flights": [{"flight_id": f4}], "travelers": [T(f"Person {i}", f"1{i}0") for i in range(5)]}), 409)
            verify("  nothing left behind", await snapshot(flight_id) == snap)
            check("flight 999999 -> 404", await c.post("/api/bookings", headers=A, json={"flights": [{"flight_id": 999999}], "travelers": [andi]}), 404)

            # ---------- 下单、付款 ----------
            r = check("create flight + hotel booking", await c.post("/api/bookings", headers=A, json=main_order), 201)
            booking = r.json()
            bid = booking["booking_id"]
            verify(f"  total = price x 2 + room x 5 nights = {expected_total:,.0f}", booking["total_amount"] == expected_total, booking["total_amount"])
            verify("  status pending", booking["status"] == "pending")
            seats = (await q("SELECT available_seats FROM flights WHERE flight_id = :f", f=flight_id))[0][0]
            verify("  2 seats taken by the trigger", seats == before[0] - 2, f"{before[0]} -> {seats}")
            r = check("payment fails", await c.post(f"/api/bookings/{bid}/payments", headers=A, json={"method": "card", "result": "failed"}), 200)
            verify("  still pending", r.json()["status"] == "pending")
            check("another customer pays -> 404", await c.post(f"/api/bookings/{bid}/payments", headers=B, json={"method": "card"}), 404)
            r = check("payment succeeds", await c.post(f"/api/bookings/{bid}/payments", headers=A, json={"method": "ewallet", "result": "success"}), 200)
            verify("  confirmed", r.json()["status"] == "confirmed")
            check("pay again -> 409", await c.post(f"/api/bookings/{bid}/payments", headers=A, json={"method": "card"}), 409)

            # ---------- 详情、我的订单 ----------
            r = check("detail (owner)", await c.get(f"/api/bookings/{bid}", headers=A), 200, False)
            d = r.json()
            verify("  1 flight, 1 hotel, 2 travelers, 2 payments, can cancel",
                   len(d["flights"]) == 1 and len(d["hotels"]) == 1 and len(d["travelers"]) == 2 and len(d["payments"]) == 2 and d["can_cancel"])
            check("detail, another customer -> 404", await c.get(f"/api/bookings/{bid}", headers=B), 404)
            check("detail, admin -> 200", await c.get(f"/api/bookings/{bid}", headers=ADM), 200, False)
            r = check("my bookings", await c.get("/api/bookings/my?page=1&size=20", headers=A), 200, False)
            mine = next((i for i in r.json()["items"] if i["booking_id"] == bid), None)
            created = [i["created_at"] for i in r.json()["items"]]
            verify("  newest first, item_types is a list", created == sorted(created, reverse=True) and mine and mine["item_types"] == ["flight", "hotel"])
            r = check("my bookings status=cancelled", await c.get("/api/bookings/my?status=cancelled", headers=A), 200, False)
            verify("  only cancelled", all(i["status"] == "cancelled" for i in r.json()["items"]))
            check("my bookings status=bad -> 422", await c.get("/api/bookings/my?status=bad", headers=A), 422, False)

            # ---------- 取消 ----------
            check("another customer cancels -> 409", await c.post(f"/api/bookings/{bid}/cancel", headers=B), 409)
            check("owner cancels -> 204", await c.post(f"/api/bookings/{bid}/cancel", headers=A), 204)
            seats = (await q("SELECT available_seats FROM flights WHERE flight_id = :f", f=flight_id))[0][0]
            verify("  seats given back by the trigger", seats == before[0], seats)
            r = await c.get(f"/api/bookings/{bid}", headers=A)
            verify("  cancelled, can no longer cancel", r.json()["status"] == "cancelled" and not r.json()["can_cancel"])
            check("cancel again -> 409", await c.post(f"/api/bookings/{bid}/cancel", headers=A), 409)

            # ---------- 套餐：订一位，名额 -1；取消后还回来 ----------
            r = check("package booking", await c.post("/api/bookings", headers=A, json={"packages": [{"schedule_id": schedule_id}], "travelers": [T("Pkg Person", "201")]}), 201)
            slots = (await q("SELECT available_slots FROM package_schedules WHERE schedule_id = :s", s=schedule_id))[0][0]
            verify("  1 slot taken", slots == slots_before - 1, f"{slots_before} -> {slots}")
            check("cancel package booking", await c.post(f"/api/bookings/{r.json()['booking_id']}/cancel", headers=A), 204)
            slots = (await q("SELECT available_slots FROM package_schedules WHERE schedule_id = :s", s=schedule_id))[0][0]
            verify("  slot given back", slots == slots_before, slots)

            # ---------- 并发：两个客户同时抢最后 2 个座位、最后 1 间房，必须一个成功一个被拒 ----------
            # asyncio.gather：两个请求同时发出去，同时等结果
            rs = await asyncio.gather(
                c.post("/api/bookings", headers=A, json={"flights": [{"flight_id": f2}], "travelers": [T("Race One", "301"), T("Race Two", "302")]}),
                c.post("/api/bookings", headers=B, json={"flights": [{"flight_id": f2}], "travelers": [T("Race Three", "303"), T("Race Four", "304")]}))
            verify("race for the last 2 seats -> one 201, one 409", sorted(r.status_code for r in rs) == [201, 409], [(r.status_code, r.json().get("detail")) for r in rs])
            stay = {"room_type_id": single, "check_in": str(test_day), "check_out": str(test_day + timedelta(days=3)), "num_rooms": 1}
            rs = await asyncio.gather(c.post("/api/bookings", headers=A, json={"hotels": [stay], "travelers": [T("Room Guest", "401")]}),
                                      c.post("/api/bookings", headers=B, json={"hotels": [stay], "travelers": [T("Room Guest", "402")]}))
            verify("race for the last room -> one 201, one 409", sorted(r.status_code for r in rs) == [201, 409], [(r.status_code, r.json().get("detail")) for r in rs])

            # ---------- 评价 ----------
            no_trip = (await q("""SELECT p.package_id FROM tour_packages p WHERE NOT EXISTS (
                                    SELECT 1 FROM bookings b JOIN package_bookings pb ON pb.booking_id = b.booking_id
                                      JOIN package_schedules s ON s.schedule_id = pb.schedule_id
                                     WHERE b.user_id = 2 AND b.status = 'completed' AND s.package_id = p.package_id) LIMIT 1"""))[0][0]
            check("review without a completed trip -> 409", await c.post("/api/reviews", headers=A, json={"package_id": no_trip, "rating": 5}), 409)
            check("rating 6 -> 422", await c.post("/api/reviews", headers=A, json={"package_id": no_trip, "rating": 6}), 422, False)
            # 找一个「订单已完成、但还没评价过这个套餐」的客户（种子里故意给 Andi 的订单 9 留了一个）
            eligible = await q("""SELECT u.email, s.package_id, b.booking_id FROM bookings b JOIN users u ON u.user_id = b.user_id
                                    JOIN package_bookings pb ON pb.booking_id = b.booking_id
                                    JOIN package_schedules s ON s.schedule_id = pb.schedule_id
                                    LEFT JOIN reviews r ON r.user_id = b.user_id AND r.package_id = s.package_id
                                   WHERE b.status = 'completed' AND r.review_id IS NULL AND u.is_active AND u.role = 'customer' LIMIT 1""")
            if eligible:
                email, package_id, ebid = eligible[0]
                R = await login(c, email, CUSTOMER_PASSWORD)
                d = (await c.get(f"/api/bookings/{ebid}", headers=R)).json()
                verify(f"  booking {ebid} shows can_review for package {package_id}", any(p["package_id"] == package_id and p["can_review"] for p in d["packages"]))
                r = check("review when eligible -> 201", await c.post("/api/reviews", headers=R, json={"package_id": package_id, "rating": 4, "comment": "  ZZ test review  "}), 201)
                review_id = r.json().get("review_id")
                check("review the same package again -> 409", await c.post("/api/reviews", headers=R, json={"package_id": package_id, "rating": 4}), 409)
                d = (await c.get(f"/api/bookings/{ebid}", headers=R)).json()
                verify("  can_review now false", not any(p["package_id"] == package_id and p["can_review"] for p in d["packages"]))
            else:
                print("SKIP  no completed, unreviewed package booking in the data")
    finally:
        # ---------- 清理：只删带标记的数据 ----------
        await delete_bookings(await bookings_of_test_travelers(PREFIX))
        await x("DELETE FROM travelers WHERE passport_no LIKE :p", p=PREFIX + "%")
        if review_id:
            await x("DELETE FROM reviews WHERE review_id = :r", r=review_id)
        if hotel_id:
            await x("DELETE FROM room_types WHERE hotel_id = :h", h=hotel_id)
        await x("DELETE FROM hotels WHERE name = :h", h=HOTEL)
        await x("DELETE FROM flights WHERE flight_no IN ('ZZ0004', 'ZZ0002')")
        after = await snapshot(flight_id)
        print("snapshot after: ", after)
        verify("database back to original state", after == before)
        await finish()


if __name__ == "__main__":
    asyncio.run(main())
