# =====================================================================
# tests/test_catalog.py —— 前台查询：目的地、航空公司、机票搜索、酒店搜索、套餐、评价
#
# 运行：.venv\Scripts\python -m tests.test_catalog
# 只读，不改数据库。
# 日期不写死：机票从数据库里挑一班「明天以后起飞、还有座位」的航班来搜，酒店按「今天 + N 天」搜，
# 这样过了某个日期测试也不会失效（12 月演示前还要跑）。
# =====================================================================

import asyncio
from datetime import date, timedelta

from tests.helpers import check, client, finish, q, verify


def is_sorted(values, reverse=False) -> bool:
    """检查是否已经排好序。先转成列表：传进来的常常是生成器，只能遍历一次，
    直接写 list(values) == sorted(values) 的话，sorted 拿到的是已经被读空的生成器。"""
    values = list(values)
    return values == sorted(values, reverse=reverse)


async def main():
    async with client() as c:
        # ---------- 目的地、航空公司 ----------
        r = check("destinations", await c.get("/api/destinations"), 200, False)
        verify("  all, sorted by city", len(r.json()) == (await q("SELECT COUNT(*) FROM destinations"))[0][0]
               and is_sorted(d["city"] for d in r.json()))
        r = check("popular destinations", await c.get("/api/destinations/popular?limit=8"), 200, False)
        verify("  at most 8, most bookings first", len(r.json()) <= 8 and is_sorted((d["bookings"] for d in r.json()), reverse=True),
               [(d["city"], d["bookings"]) for d in r.json()])
        check("popular limit=0 -> 422", await c.get("/api/destinations/popular?limit=0"), 422, False)
        r = check("airlines", await c.get("/api/airlines"), 200, False)
        verify("  all airlines", len(r.json()) == (await q("SELECT COUNT(*) FROM airlines"))[0][0])

        # ---------- 机票搜索（报告 Q1） ----------
        origin, dest, day = (await q("""SELECT origin_id, dest_id, DATE(depart_time) FROM flights
                                         WHERE depart_time > NOW() + INTERVAL 1 DAY AND is_active AND available_seats >= 2
                                         ORDER BY depart_time LIMIT 1"""))[0]
        query = f"origin_id={origin}&dest_id={dest}&date={day}&passengers=2"
        r = check(f"flights search ({origin}->{dest} on {day}, 2 pax)", await c.get(f"/api/flights/search?{query}"), 200, False)
        flights = r.json()
        expected = (await q("""SELECT COUNT(*) FROM flights WHERE origin_id = :o AND dest_id = :d AND DATE(depart_time) = :day
                                 AND depart_time > NOW() AND is_active AND available_seats >= 2""", o=origin, d=dest, day=day))[0][0]
        verify("  same flights as SQL, cheapest first", len(flights) == expected > 0 and is_sorted(f["price"] for f in flights), f"{len(flights)} vs {expected}")
        verify("  prices are numbers, not strings", isinstance(flights[0]["price"], float))
        r = check("flights sort=depart", await c.get(f"/api/flights/search?{query}&sort=depart"), 200, False)
        verify("  earliest first", is_sorted(f["depart_time"] for f in r.json()))
        airline = (await q("SELECT airline_id FROM airlines WHERE code = :c", c=flights[0]["airline_code"]))[0][0]
        r = check("flights airline filter", await c.get(f"/api/flights/search?{query}&airline_ids={airline}"), 200, False)
        verify("  only that airline", r.json() and all(f["airline_code"] == flights[0]["airline_code"] for f in r.json()))
        check("flight detail", await c.get(f"/api/flights/{flights[0]['flight_id']}"), 200, False)
        check("passengers=99 -> 422", await c.get(f"/api/flights/search?origin_id=1&dest_id=2&date={day}&passengers=99"), 422, False)
        check("date 05/11/2026 -> 422", await c.get("/api/flights/search?origin_id=1&dest_id=2&date=05/11/2026"), 422, False)
        check("flight 999999 -> 404", await c.get("/api/flights/999999"), 404)

        # ---------- 低价日历（报告 Q20） ----------
        # 和上面的搜索用同一组条件：日历里「那一天」的最低价和班次，必须和搜索结果对得上
        r = check("flight calendar", await c.get(f"/api/flights/calendar?{query}"), 200, False)
        calendar = r.json()
        start = max(day - timedelta(days=3), date.today())
        verify("  7 days in a row, from 3 days before (never before today)",
               [d["day"] for d in calendar] == [str(start + timedelta(days=i)) for i in range(7)],
               [d["day"] for d in calendar])
        that_day = next(d for d in calendar if d["day"] == str(day))
        verify("  that day: same cheapest price and count as the search",
               that_day["min_price"] == min(f["price"] for f in flights) and that_day["flights"] == len(flights), that_day)
        verify("  days without flights have no price", all((d["min_price"] is None) == (d["flights"] == 0) for d in calendar))
        check("calendar passengers=99 -> 422",
              await c.get(f"/api/flights/calendar?origin_id={origin}&dest_id={dest}&date={day}&passengers=99"), 422, False)

        # ---------- 特价机票（报告 Q21） ----------
        r = check("flight deals from Jakarta", await c.get("/api/flights/deals?origin_id=1&limit=5"), 200, False)
        deals = r.json()
        # 用 GROUP BY + MIN 另算一遍每个目的地的最低价，和窗口函数的结果对比
        cheapest = {dest_id: float(price) for dest_id, price in await q(
            """SELECT dest_id, MIN(price) FROM flights WHERE origin_id = 1 AND depart_time > NOW()
                 AND is_active AND available_seats > 0 GROUP BY dest_id""")}
        verify("  one per destination, its cheapest flight, cheapest first",
               0 < len(deals) <= 5 and len({x["destination_id"] for x in deals}) == len(deals)
               and all(x["price"] == cheapest[x["destination_id"]] for x in deals)
               and is_sorted(x["price"] for x in deals), [(x["city"], x["price"]) for x in deals])
        verify("  the 5 cheapest destinations", [x["price"] for x in deals] == sorted(cheapest.values())[:5])
        check("deals limit=0 -> 422", await c.get("/api/flights/deals?origin_id=1&limit=0"), 422, False)

        # ---------- 酒店搜索（Q2）和房型剩余（Q3） ----------
        check_in = date.today() + timedelta(days=30)
        stay = f"check_in={check_in}&check_out={check_in + timedelta(days=5)}"
        r = check("hotels search (Tokyo, 5 nights)", await c.get(f"/api/hotels/search?destination_id=2&{stay}&rooms=1&guests=2"), 200, False)
        hotels = r.json()
        tokyo = {row[0] for row in await q("SELECT hotel_id FROM hotels WHERE destination_id = 2 AND is_active")}
        verify("  only Tokyo hotels with rooms left, cheapest first",
               hotels and {h["hotel_id"] for h in hotels} <= tokyo and all(h["rooms_left"] > 0 for h in hotels)
               and is_sorted(h["price_from"] for h in hotels))
        r = check("hotels min_star=5 (Bali)", await c.get(f"/api/hotels/search?destination_id=3&{stay}&min_star=5"), 200, False)
        verify("  only 5-star", r.json() and all(h["star_rating"] == 5 for h in r.json()))
        r = check("hotels 9 guests in 1 room", await c.get(f"/api/hotels/search?destination_id=2&{stay}&rooms=1&guests=9"), 200, False)
        verify("  nobody fits 9 in one room", r.json() == [])
        check("check-out = check-in -> 400", await c.get(f"/api/hotels/search?destination_id=2&check_in={check_in}&check_out={check_in}"), 400)
        past = date.today() - timedelta(days=3)
        check("check-in in the past -> 400", await c.get(f"/api/hotels/search?destination_id=2&check_in={past}&check_out={past + timedelta(days=2)}"), 400)
        check("31 nights -> 400", await c.get(f"/api/hotels/search?destination_id=2&check_in={check_in}&check_out={check_in + timedelta(days=31)}"), 400)
        hotel_id = hotels[0]["hotel_id"]
        check("hotel detail", await c.get(f"/api/hotels/{hotel_id}"), 200, False)
        check("hotel 999999 -> 404", await c.get("/api/hotels/999999"), 404)
        r = check("hotel rooms", await c.get(f"/api/hotels/{hotel_id}/rooms?{stay}"), 200, False)
        rooms = r.json()
        verify("  every room type, 0 <= rooms_left <= total_rooms",
               len(rooms) == (await q("SELECT COUNT(*) FROM room_types WHERE hotel_id = :h", h=hotel_id))[0][0]
               and all(0 <= rt["rooms_left"] <= rt["total_rooms"] for rt in rooms))
        check("hotel rooms 999999 -> 404", await c.get(f"/api/hotels/999999/rooms?{stay}"), 404)

        # ---------- 套餐（Q4、Q5）和评价 ----------
        active = (await q("SELECT COUNT(*) FROM tour_packages WHERE is_active"))[0][0]
        r = check("packages (sort=rating)", await c.get("/api/packages?page=1&size=9"), 200, False)
        page = r.json()
        verify("  only active ones, best rated first", page["total"] == active and page["size"] == 9
               and is_sorted((p["avg_rating"] for p in page["items"]), reverse=True))
        r = check("packages sort=price", await c.get("/api/packages?sort=price"), 200, False)
        verify("  cheapest first", is_sorted(p["base_price"] for p in r.json()["items"]))
        r = check("packages destination_id=2", await c.get("/api/packages?destination_id=2"), 200, False)
        verify("  only Tokyo", r.json()["items"] and all(p["city"] == "Tokyo" for p in r.json()["items"]))
        p1 = (await c.get("/api/packages?page=1&size=3")).json()
        p2 = (await c.get("/api/packages?page=2&size=3")).json()
        verify("  paging: page 2 continues page 1", p2["page"] == 2 and not {p["package_id"] for p in p1["items"]} & {p["package_id"] for p in p2["items"]})
        check("sort=bad -> 422", await c.get("/api/packages?sort=bad"), 422, False)
        r = check("featured packages", await c.get("/api/packages/featured?limit=6"), 200, False)
        verify("  at most 6", 0 < len(r.json()) <= 6)
        r = check("package detail", await c.get("/api/packages/1"), 200, False)
        verify("  only departures after today", all(s["start_date"] > str(date.today()) for s in r.json()["schedules"]))
        # 评分分布：挑评价最多的套餐，逐个星级和 GROUP BY 的结果对比
        top = (await q("SELECT package_id FROM reviews GROUP BY package_id ORDER BY COUNT(*) DESC, package_id LIMIT 1"))[0][0]
        detail = check(f"package {top} detail (rating breakdown)", await c.get(f"/api/packages/{top}"), 200, False).json()
        by_star = dict(await q("SELECT rating, COUNT(*) FROM reviews WHERE package_id = :p GROUP BY rating", p=top))
        verify("  5 rows from 5 to 1 stars, counts match SQL",
               [x["rating"] for x in detail["rating_counts"]] == [5, 4, 3, 2, 1]
               and all(x["count"] == by_star.get(x["rating"], 0) for x in detail["rating_counts"])
               and sum(x["count"] for x in detail["rating_counts"]) == detail["review_count"], detail["rating_counts"])
        sold = (await q("SELECT people_sold FROM v_package_stats WHERE package_id = :p", p=top))[0][0]
        verify("  people_sold comes from v_package_stats", detail["people_sold"] == sold, f"{detail['people_sold']} vs {sold}")
        check("package 999999 -> 404", await c.get("/api/packages/999999"), 404)
        r = check("package reviews", await c.get("/api/packages/2/reviews?page=1&size=2"), 200, False)
        reviews = (await q("SELECT COUNT(*) FROM reviews WHERE package_id = 2"))[0][0]
        verify("  total + newest first", r.json()["total"] == reviews and is_sorted((x_["created_at"] for x_ in r.json()["items"]), reverse=True))
    await finish()


if __name__ == "__main__":
    asyncio.run(main())
