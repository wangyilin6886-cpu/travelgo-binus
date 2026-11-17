# =====================================================================
# tests/test_admin_products_orders.py —— 后台：图片上传、酒店 + 房型、套餐 + 出发日期、订单管理（含 CSV 导出）
#
# 运行：.venv\Scripts\python -m tests.test_admin_products_orders
#
# 测试数据（结束时只删除这些）：
#   名字以 "ZZ Admin Test" 开头的酒店（含房型）和套餐（含出发日期）
#   护照号以 ZZTP 开头的旅客和他们的订单
#   用户 zz-csv-test@example.com（名字故意以 = 开头，测 CSV 注入）
#   本次测试上传的图片文件（static/uploads 里新出现的文件）
# 几个部分要按顺序跑：订单管理那部分要用前面建的房型和套餐订单，编号存在 ids 里传过去。
# =====================================================================

import asyncio
import csv
import io
import os
from datetime import date, timedelta
from pathlib import Path

from tests.helpers import (ADMIN, ANDI, CUSTOMER_PASSWORD, abort, check, client, delete_bookings, finish, login, q,
                           traveler, verify, x, bookings_of_test_travelers)

PREFIX = "ZZTP"
NAME = "ZZ Admin Test"
CSV_EMAIL = "zz-csv-test@example.com"
UPLOAD_DIR = Path("static/uploads")


def T(name: str, n: str) -> dict:
    return traveler(name, f"{PREFIX}{n}")


async def snapshot():
    return tuple((await q("""SELECT (SELECT COUNT(*) FROM hotels), (SELECT COUNT(*) FROM room_types),
                                    (SELECT COUNT(*) FROM tour_packages), (SELECT COUNT(*) FROM package_schedules),
                                    (SELECT COUNT(*) FROM bookings), (SELECT COUNT(*) FROM travelers),
                                    (SELECT COUNT(*) FROM booking_travelers), (SELECT COUNT(*) FROM payments),
                                    (SELECT COUNT(*) FROM reviews), (SELECT COUNT(*) FROM users),
                                    (SELECT SUM(available_seats) FROM flights), (SELECT SUM(available_slots) FROM package_schedules),
                                    (SELECT GROUP_CONCAT(status ORDER BY booking_id) FROM bookings),
                                    (SELECT SUM(is_active) FROM hotels), (SELECT SUM(is_active) FROM tour_packages)"""))[0])


# =====================================================================
# 图片上传
# =====================================================================

async def uploads(c, ADM, CUS, made_files: set):
    print("\n==== uploads ====")
    before = set(os.listdir(UPLOAD_DIR))
    # 三种格式各造一个「文件头正确」的小文件：后端只看开头几个字节判断格式
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
    jpg = b"\xff\xd8\xff\xe0" + b"\x00" * 100
    webp = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 100
    for kind, data, ext, content_type in (("png", png, ".png", "image/png"), ("jpg", jpg, ".jpg", "image/jpeg"),
                                          ("webp", webp, ".webp", "image/webp")):
        # files={"file": (文件名, 内容, 类型)}：httpx 按 multipart/form-data 上传，字段名 file
        r = check(f"upload {kind}", await c.post("/api/admin/uploads", headers=ADM, files={"file": (f"cover.{kind}", data, content_type)}), 201)
        url = r.json().get("url", "")
        verify(f"  url /static/uploads/<32 hex>{ext}", url.startswith("/static/uploads/") and url.endswith(ext)
               and len(url.split("/")[-1]) == 32 + len(ext), url)
        back = await c.get(url)
        verify("  the file is served back unchanged", back.status_code == 200 and back.content == data)
    check("exe renamed to .jpg -> 400", await c.post("/api/admin/uploads", headers=ADM, files={"file": ("cat.jpg", b"MZ\x90\x00 not an image", "image/jpeg")}), 400)
    check("empty file -> 400", await c.post("/api/admin/uploads", headers=ADM, files={"file": ("e.png", b"", "image/png")}), 400)
    check("2 MB + 1 byte -> 400", await c.post("/api/admin/uploads", headers=ADM, files={"file": ("big.png", png + b"\x00" * (2 * 1024 * 1024 - len(png) + 1), "image/png")}), 400)
    check("exactly 2 MB -> 201", await c.post("/api/admin/uploads", headers=ADM, files={"file": ("ok.png", png + b"\x00" * (2 * 1024 * 1024 - len(png)), "image/png")}), 201, False)
    check("no file -> 422", await c.post("/api/admin/uploads", headers=ADM), 422, False)
    check("customer upload -> 403", await c.post("/api/admin/uploads", headers=CUS, files={"file": ("a.png", png, "image/png")}), 403)
    new = set(os.listdir(UPLOAD_DIR)) - before
    made_files.update(new)
    verify("  exactly 4 files written", len(new) == 4, sorted(new))


# =====================================================================
# 酒店和房型
# =====================================================================

async def hotels(c, ADM, CUS, ids: dict):
    print("\n==== hotels & room types ====")
    r = check("list hotels", await c.get("/api/admin/hotels", headers=ADM), 200, False)
    h1 = next(h for h in r.json() if h["hotel_id"] == 1)
    verify("  all hotels, room_type_count, contract fields",
           len(r.json()) == (await q("SELECT COUNT(*) FROM hotels"))[0][0]
           and h1["room_type_count"] == (await q("SELECT COUNT(*) FROM room_types WHERE hotel_id = 1"))[0][0]
           and set(h1) == {"hotel_id", "name", "destination_id", "city", "star_rating", "room_type_count", "is_active"})

    body = {"destination_id": 2, "name": f" {NAME} Hotel ", "address": "Test street 1", "star_rating": 4,
            "description": None, "image_url": "/static/images/dest-01-jakarta.jpg"}
    r = check("create hotel", await c.post("/api/admin/hotels", headers=ADM, json=body), 201)
    hid = ids["hotel"] = r.json().get("hotel_id")
    verify("  detail shape, no room types yet, name trimmed",
           r.json().get("room_types") == [] and r.json().get("name") == f"{NAME} Hotel" and r.json().get("is_active") is True)
    check("6 stars -> 422", await c.post("/api/admin/hotels", headers=ADM, json={**body, "star_rating": 6}), 422, False)
    check("destination 999 -> 400 (foreign key)", await c.post("/api/admin/hotels", headers=ADM, json={**body, "destination_id": 999}), 400)
    check("blank address -> 422", await c.post("/api/admin/hotels", headers=ADM, json={**body, "address": "  "}), 422, False)
    check("hotel 999999 -> 404", await c.get("/api/admin/hotels/999999", headers=ADM), 404)
    r = check("update hotel", await c.put(f"/api/admin/hotels/{hid}", headers=ADM, json={**body, "star_rating": 5, "description": "Updated"}), 200)
    verify("  saved", r.json().get("star_rating") == 5 and r.json().get("description") == "Updated")
    check("update hotel 999999 -> 404", await c.put("/api/admin/hotels/999999", headers=ADM, json=body), 404)

    room = {"name": "ZZ Twin", "capacity": 2, "price_per_night": 800000, "total_rooms": 3}
    r = check("create room type", await c.post(f"/api/admin/hotels/{hid}/room-types", headers=ADM, json=room), 201)
    rid = ids["room"] = r.json().get("room_type_id")
    verify("  contract fields", set(r.json()) == {"room_type_id", "name", "capacity", "price_per_night", "total_rooms"})
    check("same room name in this hotel -> 409", await c.post(f"/api/admin/hotels/{hid}/room-types", headers=ADM, json=room), 409)
    check("capacity 11 -> 422", await c.post(f"/api/admin/hotels/{hid}/room-types", headers=ADM, json={**room, "name": "ZZ Big", "capacity": 11}), 422, False)
    check("room type for hotel 999999 -> 404", await c.post("/api/admin/hotels/999999/room-types", headers=ADM, json=room), 404)
    detail = (await c.get(f"/api/admin/hotels/{hid}", headers=ADM)).json()
    verify("  hotel detail lists it", [rt["room_type_id"] for rt in detail["room_types"]] == [rid])

    # 停用后前台搜不到
    check_in = date.today() + timedelta(days=20)
    search = f"/api/hotels/search?destination_id=2&check_in={check_in}&check_out={check_in + timedelta(days=3)}&rooms=1&guests=1"
    verify("  public search finds the new hotel", any(h["hotel_id"] == hid for h in (await c.get(search)).json()))
    check("deactivate hotel -> 204", await c.patch(f"/api/admin/hotels/{hid}/status", headers=ADM, json={"is_active": False}), 204)
    verify("  hidden from public search", all(h["hotel_id"] != hid for h in (await c.get(search)).json()))
    check("activate hotel -> 204", await c.patch(f"/api/admin/hotels/{hid}/status", headers=ADM, json={"is_active": True}), 204)

    # 3 间里订出 2 间（连住 3 晚），再试着把总间数改小
    check("customer books 2 rooms for 3 nights", await c.post("/api/bookings", headers=CUS, json={
        "hotels": [{"room_type_id": rid, "check_in": str(check_in), "check_out": str(check_in + timedelta(days=3)), "num_rooms": 2}],
        "travelers": [T("ZZ Hotel Guest", "01")]}), 201, False)
    r = check("total rooms 1 (< 2 booked) -> 400", await c.put(f"/api/admin/room-types/{rid}", headers=ADM, json={**room, "total_rooms": 1}), 400)
    verify("  message names the night", r.json().get("detail") == f"2 rooms already booked on {check_in}; total rooms cannot be lower than that", r.json())
    r = check("total rooms 2 (= booked) -> 200", await c.put(f"/api/admin/room-types/{rid}", headers=ADM, json={**room, "total_rooms": 2, "price_per_night": 900000}), 200)
    verify("  saved", r.json().get("total_rooms") == 2 and r.json().get("price_per_night") == 900000.0)
    rooms = (await c.get(f"/api/hotels/{hid}/rooms?check_in={check_in}&check_out={check_in + timedelta(days=1)}")).json()
    verify("  public rooms_left is 0, not negative", rooms and rooms[0]["rooms_left"] == 0, rooms)
    check("create a 2nd room type", await c.post(f"/api/admin/hotels/{hid}/room-types", headers=ADM, json={**room, "name": "ZZ Suite"}), 201, False)
    suite = (await q("SELECT room_type_id FROM room_types WHERE hotel_id = :h AND name = 'ZZ Suite'", h=hid))[0][0]
    check("rename it to ZZ Twin -> 409", await c.put(f"/api/admin/room-types/{suite}", headers=ADM, json={**room, "name": "ZZ Twin"}), 409)
    check("update room type 999999 -> 404", await c.put("/api/admin/room-types/999999", headers=ADM, json=room), 404)
    r = check("delete a booked room type -> 409", await c.delete(f"/api/admin/room-types/{rid}", headers=ADM), 409)
    verify("  message", r.json().get("detail") == "Cannot delete room type ZZ Twin: it is used by 1 booking", r.json())
    check("delete an unbooked room type -> 204", await c.delete(f"/api/admin/room-types/{suite}", headers=ADM), 204)
    check("delete it again -> 404", await c.delete(f"/api/admin/room-types/{suite}", headers=ADM), 404)
    hotels_now = (await c.get("/api/admin/hotels", headers=ADM)).json()
    verify("  list shows room_type_count 1", next(h for h in hotels_now if h["hotel_id"] == hid)["room_type_count"] == 1)


# =====================================================================
# 套餐和出发日期
# =====================================================================

async def packages(c, ADM, CUS, ids: dict):
    print("\n==== packages & departures ====")
    r = check("list packages", await c.get("/api/admin/packages", headers=ADM), 200, False)
    p1 = next(p for p in r.json() if p["package_id"] == 1)
    verify("  schedule_count includes past departures", p1["schedule_count"] == (await q("SELECT COUNT(*) FROM package_schedules WHERE package_id = 1"))[0][0])
    r = check("package 1 detail", await c.get("/api/admin/packages/1", headers=ADM), 200, False)
    starts = [s["start_date"] for s in r.json()["schedules"]]
    verify("  every departure, by date", len(starts) == p1["schedule_count"] and starts == sorted(starts))

    body = {"destination_id": 3, "title": f"{NAME} Package", "description": "Test", "itinerary": "Day 1\nDay 2\nDay 3",
            "duration_days": 3, "base_price": 2000000, "image_url": None}
    r = check("create package", await c.post("/api/admin/packages", headers=ADM, json=body), 201)
    pid = r.json().get("package_id")
    verify("  detail shape, no departures yet", r.json().get("schedules") == [] and r.json().get("itinerary") == "Day 1\nDay 2\nDay 3")
    check("31 days -> 422", await c.post("/api/admin/packages", headers=ADM, json={**body, "duration_days": 31}), 422, False)
    check("price 0 -> 422", await c.post("/api/admin/packages", headers=ADM, json={**body, "base_price": 0}), 422, False)
    check("destination 999 -> 400 (foreign key)", await c.post("/api/admin/packages", headers=ADM, json={**body, "destination_id": 999}), 400)
    check("package 999999 -> 404", await c.get("/api/admin/packages/999999", headers=ADM), 404)

    start = date.today() + timedelta(days=30)
    dep1 = {"start_date": str(start), "end_date": str(start + timedelta(days=2)), "total_slots": 5}
    r = check("create departure", await c.post(f"/api/admin/packages/{pid}/schedules", headers=ADM, json=dep1), 201)
    s1 = r.json().get("schedule_id")
    verify("  trigger: available = total", r.json().get("available_slots") == 5 and r.json().get("total_slots") == 5)
    wrong = start + timedelta(days=5)
    r = check("wrong length -> 400", await c.post(f"/api/admin/packages/{pid}/schedules", headers=ADM, json={**dep1, "start_date": str(wrong), "end_date": str(wrong)}), 400)
    verify("  message gives the right end date", r.json().get("detail") == f"This package lasts 3 days, so a departure on {wrong} must end on {wrong + timedelta(days=2)}", r.json())
    check("starting today -> 400", await c.post(f"/api/admin/packages/{pid}/schedules", headers=ADM, json={"start_date": str(date.today()), "end_date": str(date.today() + timedelta(days=2)), "total_slots": 5}), 400)
    check("same start date -> 409", await c.post(f"/api/admin/packages/{pid}/schedules", headers=ADM, json=dep1), 409)
    check("departure for package 999999 -> 404", await c.post("/api/admin/packages/999999/schedules", headers=ADM, json=dep1), 404)
    dep2 = {"start_date": str(start + timedelta(days=10)), "end_date": str(start + timedelta(days=12)), "total_slots": 5}
    r = check("create a 2nd departure", await c.post(f"/api/admin/packages/{pid}/schedules", headers=ADM, json=dep2), 201, False)
    s2 = r.json().get("schedule_id")

    check("deactivate package -> 204", await c.patch(f"/api/admin/packages/{pid}/status", headers=ADM, json={"is_active": False}), 204)
    verify("  hidden from the public list", all(p["package_id"] != pid for p in (await c.get("/api/packages?size=100")).json()["items"]))
    check("booking a deactivated package -> 409", await c.post("/api/bookings", headers=CUS, json={"packages": [{"schedule_id": s1}], "travelers": [T("ZZ Pkg A", "11")]}), 409)
    check("activate package -> 204", await c.patch(f"/api/admin/packages/{pid}/status", headers=ADM, json={"is_active": True}), 204)

    r = check("customer books 2 people", await c.post("/api/bookings", headers=CUS, json={
        "packages": [{"schedule_id": s1}], "travelers": [T("ZZ Pkg A", "11"), T("ZZ Pkg B", "12")]}), 201, False)
    ids["package_booking"] = r.json().get("booking_id")
    r = check("total slots 1 (< 2 sold) -> 400 (CHECK)", await c.put(f"/api/admin/schedules/{s1}", headers=ADM, json={**dep1, "total_slots": 1}), 400)
    verify("  CHECK message", r.json().get("detail") == "Total slots cannot be lower than the slots already sold", r.json())
    r = check("total slots 6", await c.put(f"/api/admin/schedules/{s1}", headers=ADM, json={**dep1, "total_slots": 6}), 200)
    verify("  trigger: available 4 (6 - 2 sold), read back with refresh", r.json().get("available_slots") == 4, r.json())
    check("move it onto the 2nd departure's date -> 409", await c.put(f"/api/admin/schedules/{s1}", headers=ADM, json={**dep2, "total_slots": 6}), 409)
    check("update departure 999999 -> 404", await c.put("/api/admin/schedules/999999", headers=ADM, json=dep1), 404)

    # 套餐改成 4 天后，已有的 3 天出发日期再保存就要改结束日期
    r = check("update package to 4 days", await c.put(f"/api/admin/packages/{pid}", headers=ADM, json={**body, "duration_days": 4}), 200)
    verify("  detail has both departures", len(r.json().get("schedules", [])) == 2)
    check("old 3-day departure now fails the length rule -> 400", await c.put(f"/api/admin/schedules/{s2}", headers=ADM, json=dep2), 400)
    check("fixed to 4 days -> 200", await c.put(f"/api/admin/schedules/{s2}", headers=ADM, json={**dep2, "end_date": str(start + timedelta(days=13))}), 200, False)
    await c.put(f"/api/admin/packages/{pid}", headers=ADM, json=body)  # 改回 3 天

    r = check("delete a booked departure -> 409", await c.delete(f"/api/admin/schedules/{s1}", headers=ADM), 409)
    verify("  message", r.json().get("detail") == f"Cannot delete the departure on {start}: it is used by 1 booking", r.json())
    check("delete an unbooked departure -> 204", await c.delete(f"/api/admin/schedules/{s2}", headers=ADM), 204)
    check("delete it again -> 404", await c.delete(f"/api/admin/schedules/{s2}", headers=ADM), 404)


# =====================================================================
# 订单管理
# =====================================================================

async def orders(c, ADM, CUS, ids: dict):
    print("\n==== admin bookings ====")
    fields = {"booking_id", "booking_code", "customer_name", "customer_email", "created_at", "status", "total_amount", "item_types"}
    r = check("list bookings", await c.get("/api/admin/bookings", headers=ADM), 200, False)
    page = r.json()
    created = [i["created_at"] for i in page["items"]]
    verify("  total, 20 per page, newest first, contract fields",
           page["total"] == (await q("SELECT COUNT(*) FROM bookings"))[0][0] and len(page["items"]) == 20
           and created == sorted(created, reverse=True) and set(page["items"][0]) == fields)
    for label, url, sql in (
        ("status=cancelled", "/api/admin/bookings?status=cancelled", "SELECT COUNT(*) FROM bookings WHERE status = 'cancelled'"),
        ("March 2026", "/api/admin/bookings?date_from=2026-03-01&date_to=2026-03-31",
         "SELECT COUNT(*) FROM bookings WHERE created_at >= '2026-03-01' AND created_at < '2026-04-01'"),
        ("q=andi (customer name)", "/api/admin/bookings?q=andi",
         "SELECT COUNT(*) FROM bookings b JOIN users u ON u.user_id = b.user_id WHERE u.full_name LIKE '%andi%'"),
        ("q=d41a9b (booking code, lowercase)", "/api/admin/bookings?q=d41a9b", "SELECT COUNT(*) FROM bookings WHERE booking_code LIKE '%D41A9B%'"),
        ("status + dates together", "/api/admin/bookings?status=completed&date_from=2026-01-01&date_to=2026-06-30",
         "SELECT COUNT(*) FROM bookings WHERE status = 'completed' AND created_at >= '2026-01-01' AND created_at < '2026-07-01'"),
    ):
        r = check(f"filter {label}", await c.get(url, headers=ADM), 200, False)
        expected = (await q(sql))[0][0]
        verify(f"  total = SQL ({expected})", r.json()["total"] == expected > 0, r.json()["total"])
    r = await c.get("/api/admin/bookings?date_from=2026-11-20&date_to=2026-11-20", headers=ADM)
    verify("  date_to includes the whole day (booking 40 was at 13:00)", any(i["booking_id"] == 40 for i in r.json()["items"]))
    for wildcard in ("%", "_"):
        r = await c.get("/api/admin/bookings", params={"q": wildcard}, headers=ADM)
        verify(f"  q={wildcard} is literal, not a wildcard", r.json()["total"] == 0, r.json()["total"])
    check("bad status -> 422", await c.get("/api/admin/bookings?status=paid", headers=ADM), 422, False)

    r = check("booking 1 detail", await c.get("/api/admin/bookings/1", headers=ADM), 200, False)
    customer = (await q("""SELECT u.user_id, u.full_name, u.email, u.phone FROM bookings b JOIN users u ON u.user_id = b.user_id
                            WHERE b.booking_id = 1"""))[0]
    verify("  customer block + the customer's detail fields",
           r.json().get("customer") == dict(zip(("user_id", "full_name", "email", "phone"), customer))
           and {"flights", "hotels", "packages", "travelers", "payments", "can_cancel"} <= set(r.json()))
    check("booking 999999 -> 404", await c.get("/api/admin/bookings/999999", headers=ADM), 404)

    # 改状态：用套餐部分建的那一单（pending）。合不合法全由触发器 trg_bookings_before_update 判断
    bid = ids["package_booking"]
    r = check("pending -> completed -> 409 (trigger)", await c.patch(f"/api/admin/bookings/{bid}/status", headers=ADM, json={"status": "completed"}), 409)
    verify("  trigger message", r.json().get("detail") == "Booking status cannot change from pending to completed", r.json())
    check("pending -> confirmed (paid offline) -> 204", await c.patch(f"/api/admin/bookings/{bid}/status", headers=ADM, json={"status": "confirmed"}), 204)
    check("confirmed -> confirmed (no change) -> 204", await c.patch(f"/api/admin/bookings/{bid}/status", headers=ADM, json={"status": "confirmed"}), 204)
    check("confirmed -> completed -> 204", await c.patch(f"/api/admin/bookings/{bid}/status", headers=ADM, json={"status": "completed"}), 204)
    verify("  saved", (await q("SELECT status FROM bookings WHERE booking_id = :b", b=bid))[0][0] == "completed")
    detail = (await c.get(f"/api/bookings/{bid}", headers=CUS)).json()
    verify("  the customer can now review the package", any(p["can_review"] for p in detail["packages"]))
    check("completed -> confirmed -> 409", await c.patch(f"/api/admin/bookings/{bid}/status", headers=ADM, json={"status": "confirmed"}), 409)
    check("status cancelled via PATCH -> 422", await c.patch(f"/api/admin/bookings/{bid}/status", headers=ADM, json={"status": "cancelled"}), 422, False)
    check("status of booking 999999 -> 404", await c.patch("/api/admin/bookings/999999/status", headers=ADM, json={"status": "confirmed"}), 404)

    # ---------- 导出 CSV ----------
    r = check("export all", await c.get("/api/admin/bookings/export.csv", headers=ADM), 200, False)
    verify("  CSV content type + download file name", r.headers["content-type"].startswith("text/csv")
           and r.headers.get("content-disposition") == 'attachment; filename="bookings.csv"')
    verify("  starts with the UTF-8 BOM (for Excel)", r.content.startswith(b"\xef\xbb\xbf"))
    rows = list(csv.reader(io.StringIO(r.text.lstrip("﻿"))))
    verify("  header + one row per booking", rows[0][0] == "Booking code" and len(rows) - 1 == (await q("SELECT COUNT(*) FROM bookings"))[0][0])
    rows = list(csv.reader(io.StringIO((await c.get("/api/admin/bookings/export.csv?status=cancelled", headers=ADM)).text.lstrip("﻿"))))
    verify("  filters apply to the export", len(rows) - 1 == (await q("SELECT COUNT(*) FROM bookings WHERE status = 'cancelled'"))[0][0]
           and all(row[4] == "cancelled" for row in rows[1:]))

    # CSV 注入：注册一个名字以 = 开头的客户并让他下一单，导出时这个名字前面必须加上单引号
    evil = '=HYPERLINK("http://example.com","x")'
    check("register a customer named like a formula", await c.post("/api/auth/register", json={"email": CSV_EMAIL, "password": CUSTOMER_PASSWORD, "full_name": evil}), 201, False)
    EVIL = await login(c, CSV_EMAIL, CUSTOMER_PASSWORD)
    stay = date.today() + timedelta(days=40)
    check("  that customer books a room", await c.post("/api/bookings", headers=EVIL, json={
        "hotels": [{"room_type_id": ids["room"], "check_in": str(stay), "check_out": str(stay + timedelta(days=1)), "num_rooms": 1}],
        "travelers": [T("ZZ Csv Guest", "21")]}), 201, False)
    rows = list(csv.reader(io.StringIO((await c.get("/api/admin/bookings/export.csv", params={"q": "HYPERLINK"}, headers=ADM)).text.lstrip("﻿"))))
    verify("  formula neutralised with a leading quote", len(rows) == 2 and rows[1][2] == "'" + evil, rows[1:])
    r = await c.get("/api/admin/bookings", params={"q": "HYPERLINK"}, headers=ADM)
    verify("  the JSON list keeps the real name", r.json()["items"][0]["customer_name"] == evil)


async def main():
    leftovers = (await q("""SELECT (SELECT COUNT(*) FROM hotels WHERE name LIKE :n) + (SELECT COUNT(*) FROM tour_packages WHERE title LIKE :n)
                                 + (SELECT COUNT(*) FROM travelers WHERE passport_no LIKE :p) + (SELECT COUNT(*) FROM users WHERE email = :e)""",
                         n=NAME + "%", p=PREFIX + "%", e=CSV_EMAIL))[0][0]
    if leftovers:
        await abort("test hotels / packages / travelers / users already exist")
    before = await snapshot()
    print("snapshot before:", before[:12])
    ids, made_files = {}, set()
    try:
        async with client() as c:
            ADM = await login(c, *ADMIN)
            CUS = await login(c, *ANDI)
            await uploads(c, ADM, CUS, made_files)
            await hotels(c, ADM, CUS, ids)
            await packages(c, ADM, CUS, ids)
            await orders(c, ADM, CUS, ids)
    finally:
        # 先删订单（含 CSV 测试用户的订单），再删旅客、用户、房型、酒店、出发日期、套餐，最后删上传的文件
        csv_bookings = [row[0] for row in await q("SELECT b.booking_id FROM bookings b JOIN users u ON u.user_id = b.user_id WHERE u.email = :e", e=CSV_EMAIL)]
        await delete_bookings(await bookings_of_test_travelers(PREFIX) + csv_bookings)
        await x("DELETE FROM travelers WHERE passport_no LIKE :p", p=PREFIX + "%")
        await x("DELETE FROM users WHERE email = :e", e=CSV_EMAIL)
        await x("DELETE FROM room_types WHERE hotel_id IN (SELECT hotel_id FROM hotels WHERE name LIKE :n)", n=NAME + "%")
        await x("DELETE FROM hotels WHERE name LIKE :n", n=NAME + "%")
        await x("DELETE FROM package_schedules WHERE package_id IN (SELECT package_id FROM tour_packages WHERE title LIKE :n)", n=NAME + "%")
        await x("DELETE FROM tour_packages WHERE title LIKE :n", n=NAME + "%")
        for name in made_files:
            (UPLOAD_DIR / name).unlink(missing_ok=True)
        after = await snapshot()
        print("\nsnapshot after: ", after[:12])
        verify("database back to original state", after == before)
        await finish()


if __name__ == "__main__":
    asyncio.run(main())
