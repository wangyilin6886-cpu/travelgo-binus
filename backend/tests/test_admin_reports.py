# =====================================================================
# tests/test_admin_reports.py —— 后台：Dashboard 和 6 个报表
#
# 运行：.venv\Scripts\python -m tests.test_admin_reports
# 只读，不改数据库。
# 每个报表都和 database/report_queries.sql 里对应的原 SQL 对比（在这里直接执行原 SQL，
# @变量换成具体的值），接口返回的每一行必须和原 SQL 的结果一样。
# =====================================================================

import asyncio
from datetime import date

from tests.helpers import ADMIN, ANDI, check, client, finish, login, q, verify


def money(value) -> float:
    """数据库的 Decimal → 接口 JSON 里的数字，方便比较。"""
    return round(float(value), 2)


async def main():
    async with client() as c:
        ADM = await login(c, *ADMIN)
        CUS = await login(c, *ANDI)

        # ---------- 权限 ----------
        for url in ("/api/admin/dashboard", "/api/admin/reports/monthly-revenue?from=2026-01&to=2026-12",
                    "/api/admin/reports/top-customers"):
            check(f"customer {url} -> 403", await c.get(url, headers=CUS), 403, False)
        check("no token dashboard -> 401", await c.get("/api/admin/dashboard"), 401, False)

        # ---------- Q12 按产品类型的月收入 ----------
        r = check("monthly revenue 2026-01..2026-12", await c.get("/api/admin/reports/monthly-revenue?from=2026-01&to=2026-12", headers=ADM), 200, False)
        api = r.json()
        raw = await q("""SELECT month, SUM(CASE WHEN item_type = 'flight' THEN revenue ELSE 0 END),
                                SUM(CASE WHEN item_type = 'hotel' THEN revenue ELSE 0 END),
                                SUM(CASE WHEN item_type = 'package' THEN revenue ELSE 0 END), SUM(revenue)
                           FROM v_monthly_revenue WHERE month BETWEEN '2026-01' AND '2026-12' GROUP BY month ORDER BY month""")
        by_month = {m: (money(a), money(b), money(p), money(t)) for m, a, b, p, t in raw}
        verify("  12 rows, January to December", [i["month"] for i in api] == [f"2026-{m:02d}" for m in range(1, 13)])
        verify("  every month equals Q12; months without revenue are 0",
               all((i["flights"], i["hotels"], i["packages"], i["total"]) == by_month.get(i["month"], (0.0, 0.0, 0.0, 0.0)) for i in api),
               f"(Q12 has {len(raw)} months with revenue)")
        check("month 2026-13 -> 422", await c.get("/api/admin/reports/monthly-revenue?from=2026-13&to=2026-12", headers=ADM), 422, False)
        check("from after to -> 400", await c.get("/api/admin/reports/monthly-revenue?from=2026-12&to=2026-01", headers=ADM), 400)
        check("missing to -> 422", await c.get("/api/admin/reports/monthly-revenue?from=2026-01", headers=ADM), 422, False)

        # ---------- Q13 畅销套餐 ----------
        r = check("top packages", await c.get("/api/admin/reports/top-packages", headers=ADM), 200, False)
        raw = await q("SELECT title, people_sold, revenue, avg_rating FROM v_package_stats ORDER BY people_sold DESC, revenue DESC LIMIT 5")
        verify("  same as Q13", [(i["title"], i["people_sold"], i["revenue"], i["avg_rating"]) for i in r.json()]
               == [(t, int(p), money(rv), money(a)) for t, p, rv, a in raw])
        check("limit 0 -> 422", await c.get("/api/admin/reports/top-packages?limit=0", headers=ADM), 422, False)

        # ---------- Q14 热门目的地 ----------
        r = check("top destinations", await c.get("/api/admin/reports/top-destinations", headers=ADM), 200, False)
        raw = await q("""SELECT d.city, COUNT(DISTINCT x.booking_id) AS bookings FROM (
                           SELECT fb.booking_id, f.dest_id AS destination_id FROM flight_bookings fb JOIN flights f ON f.flight_id = fb.flight_id
                           UNION ALL
                           SELECT hb.booking_id, h.destination_id FROM hotel_bookings hb
                             JOIN room_types rt ON rt.room_type_id = hb.room_type_id JOIN hotels h ON h.hotel_id = rt.hotel_id
                           UNION ALL
                           SELECT pb.booking_id, p.destination_id FROM package_bookings pb
                             JOIN package_schedules s ON s.schedule_id = pb.schedule_id JOIN tour_packages p ON p.package_id = s.package_id) x
                         JOIN bookings b ON b.booking_id = x.booking_id AND b.status IN ('confirmed', 'completed')
                         JOIN destinations d ON d.destination_id = x.destination_id
                         GROUP BY d.destination_id, d.city, d.country ORDER BY bookings DESC, d.city LIMIT 5""")
        verify("  same as Q14 (ties ordered by city)", [(i["city"], i["bookings"]) for i in r.json()] == [(city, n) for city, n in raw],
               [(i["city"], i["bookings"]) for i in r.json()])
        verify("  contract fields", set(r.json()[0]) == {"destination_id", "city", "country", "bookings"})

        # ---------- Q15 航班满座率 ----------
        r = check("flight load factor 2026", await c.get("/api/admin/reports/flight-load?date_from=2026-01-01T00:00:00&date_to=2026-12-31T23:59:59", headers=ADM), 200, False)
        api = r.json()
        raw = await q("""SELECT flight_no, seats_sold, load_factor_pct FROM v_flight_load
                          WHERE depart_time BETWEEN '2026-01-01' AND '2026-12-31 23:59:59'""")
        verify("  same rows as Q15", sorted((i["flight_no"], i["seats_sold"], i["load_factor_pct"]) for i in api)
               == sorted((n, s, money(p)) for n, s, p in raw), f"{len(api)} vs {len(raw)}")
        verify("  fullest first", [i["load_factor_pct"] for i in api] == sorted((i["load_factor_pct"] for i in api), reverse=True))
        check("missing date_to -> 422", await c.get("/api/admin/reports/flight-load?date_from=2026-01-01T00:00:00", headers=ADM), 422, False)
        check("dates reversed -> 400", await c.get("/api/admin/reports/flight-load?date_from=2026-12-31T00:00:00&date_to=2026-01-01T00:00:00", headers=ADM), 400)

        # ---------- Q16 酒店月入住率 ----------
        r = check("hotel occupancy 2026-07", await c.get("/api/admin/reports/hotel-occupancy?month=2026-07", headers=ADM), 200, False)
        raw = await q("""SELECT h.name, cap.room_nights, COALESCE(sold.room_nights, 0),
                                ROUND(COALESCE(sold.room_nights, 0) * 100 / cap.room_nights, 1)
                           FROM hotels h
                           JOIN (SELECT hotel_id, SUM(total_rooms) * DATEDIFF('2026-08-01', '2026-07-01') AS room_nights
                                   FROM room_types GROUP BY hotel_id) cap ON cap.hotel_id = h.hotel_id
                           LEFT JOIN (SELECT rt.hotel_id, SUM(hb.num_rooms * DATEDIFF(LEAST(hb.check_out, '2026-08-01'),
                                                                                     GREATEST(hb.check_in, '2026-07-01'))) AS room_nights
                                        FROM hotel_bookings hb JOIN room_types rt ON rt.room_type_id = hb.room_type_id
                                        JOIN bookings b ON b.booking_id = hb.booking_id AND b.status IN ('confirmed', 'completed')
                                       WHERE hb.check_in < '2026-08-01' AND hb.check_out > '2026-07-01'
                                       GROUP BY rt.hotel_id) sold ON sold.hotel_id = h.hotel_id""")
        verify("  same as Q16", sorted((i["name"], i["room_nights_available"], i["room_nights_sold"], i["occupancy_pct"]) for i in r.json())
               == sorted((n, int(a), int(s), money(p)) for n, a, s, p in raw))
        r = check("hotel occupancy 2026-02 (28 days)", await c.get("/api/admin/reports/hotel-occupancy?month=2026-02", headers=ADM), 200, False)
        rooms = (await q("SELECT SUM(total_rooms) FROM room_types WHERE hotel_id = 1"))[0][0]
        verify("  February capacity = rooms x 28", next(i for i in r.json() if i["hotel_id"] == 1)["room_nights_available"] == rooms * 28)
        check("month 2026-7 -> 422", await c.get("/api/admin/reports/hotel-occupancy?month=2026-7", headers=ADM), 422, False)

        # ---------- Q19 客户消费排行 ----------
        r = check("top customers", await c.get("/api/admin/reports/top-customers", headers=ADM), 200, False)
        raw = await q("""SELECT u.full_name, COUNT(*), SUM(b.total_amount), RANK() OVER (ORDER BY SUM(b.total_amount) DESC) AS rk
                           FROM users u JOIN bookings b ON b.user_id = u.user_id
                          WHERE b.status IN ('confirmed', 'completed')
                          GROUP BY u.user_id, u.full_name ORDER BY rk, u.user_id LIMIT 10""")
        verify("  same as Q19 (ranked)", [(i["full_name"], i["bookings"], i["spent"], i["spend_rank"]) for i in r.json()]
               == [(n, b, money(s), rk) for n, b, s, rk in raw])

        # ---------- Dashboard ----------
        r = check("dashboard", await c.get("/api/admin/dashboard", headers=ADM), 200, False)
        d = r.json()
        today, month_total, customers, pending = (await q("""
            SELECT (SELECT COUNT(*) FROM bookings WHERE DATE(created_at) = CURDATE()),
                   (SELECT COALESCE(SUM(total_amount), 0) FROM bookings WHERE status IN ('confirmed', 'completed')
                       AND YEAR(created_at) = YEAR(CURDATE()) AND MONTH(created_at) = MONTH(CURDATE())),
                   (SELECT COUNT(*) FROM users WHERE role = 'customer'),
                   (SELECT COUNT(*) FROM bookings WHERE status = 'pending')"""))[0]
        cards = d["cards"]
        verify("  4 cards (today and this month bounded on both sides)",
               (cards["bookings_today"], cards["revenue_this_month"], cards["customers"], cards["pending_bookings"])
               == (today, money(month_total), customers, pending), cards)
        months = [m["month"] for m in d["monthly_revenue"]]
        verify("  12 months ending this month", len(months) == 12 and months[-1] == f"{date.today():%Y-%m}" and months == sorted(months))
        mix = d["revenue_mix"]
        verify("  revenue mix = sum of those 12 months",
               all(abs(mix[k] - sum(m[k] for m in d["monthly_revenue"])) < 0.01 for k in ("flights", "hotels", "packages")))
        latest = [row[0] for row in await q("SELECT booking_code FROM bookings ORDER BY created_at DESC, booking_id DESC LIMIT 5")]
        verify("  latest 5 bookings", [b["booking_code"] for b in d["latest_bookings"]] == latest)
        low_flights, low_departures = (await q("""
            SELECT (SELECT COUNT(*) FROM flights WHERE depart_time > NOW() AND is_active AND available_seats < 5),
                   (SELECT COUNT(*) FROM package_schedules s JOIN tour_packages p ON p.package_id = s.package_id
                     WHERE s.start_date > CURDATE() AND p.is_active AND s.available_slots < 3)"""))[0]
        low = d["low_stock"]
        verify("  low stock = Q18, fewest left first", len(low) == low_flights + low_departures
               and [i["left_count"] for i in low] == sorted(i["left_count"] for i in low), low[:3])
        flight_rows = [i for i in low if i["kind"] == "flight"]
        if flight_rows:
            fid = (await q("SELECT flight_id FROM flights WHERE CONCAT(flight_no, ' ', DATE(depart_time)) = :i", i=flight_rows[0]["item"]))[0][0]
            verify("  flight item is 'NUMBER YYYY-MM-DD', ref_id is its flight_id", flight_rows[0]["ref_id"] == fid, flight_rows[0])
    await finish()


if __name__ == "__main__":
    asyncio.run(main())
