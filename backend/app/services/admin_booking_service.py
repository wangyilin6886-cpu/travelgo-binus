# =====================================================================
# services/admin_booking_service.py —— 后台订单管理：列表、详情、改状态、导出 CSV
#
# 和客户那边（services/booking_service.py）的分工：
#   详情直接复用 booking_service.get_booking_detail（它本来就允许管理员看任何订单），再加上客户信息；
#   取消也复用客户的取消接口（存储过程 sp_cancel_booking，管理员不受「行程已开始」的限制），这里不另写。
# =====================================================================

import csv
import io
from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking, User
from app.services import booking_service
from app.services.crud import get_or_404


# =====================================================================
# 列表和导出共用的查询
# =====================================================================

# 筛选条件，列表、总数、导出三条 SQL 共用。每个条件都写成「参数是 NULL 或者 满足条件」：
# 没传的筛选条件，参数就是 NULL，整个括号恒为真，等于没有这个条件（和「我的订单」的状态筛选同一个写法）。
FILTERS = """
 WHERE (:status IS NULL OR b.status = :status)
   AND (:date_from IS NULL OR b.created_at >= :date_from)
   AND (:date_end IS NULL OR b.created_at < :date_end)
   AND (:q IS NULL OR b.booking_code LIKE :q OR u.full_name LIKE :q)
"""

# 和「我的订单」（报告 Q9）同样的思路：订单接上明细视图 v_booking_items，GROUP_CONCAT 拼出包含哪几类产品；
# 多 JOIN 一张 users 取客户姓名和邮箱。
# 这里用 f-string 把上面的 FILTERS 拼进 SQL——拼进去的只是写死在代码里的 SQL 片段，
# 用户输入的值一律通过 :参数 传，绝不能直接拼进 SQL 字符串（否则就是 SQL 注入）。
BOOKINGS_SQL = f"""
SELECT b.booking_id, b.booking_code, u.full_name AS customer_name, u.email AS customer_email,
       b.created_at, b.status, b.total_amount,
       GROUP_CONCAT(DISTINCT i.item_type ORDER BY i.item_type) AS item_types,
       MIN(i.start_date) AS trip_start, MAX(i.end_date) AS trip_end
  FROM bookings b
  JOIN users u           ON u.user_id = b.user_id
  JOIN v_booking_items i ON i.booking_id = b.booking_id
{FILTERS}
 GROUP BY b.booking_id
 ORDER BY b.created_at DESC, b.booking_id DESC
"""

PAGE_SQL = text(BOOKINGS_SQL + " LIMIT :limit OFFSET :offset")  # 列表：分页
EXPORT_SQL = text(BOOKINGS_SQL)                                  # 导出：全部符合条件的订单
# 总条数：不用接明细（每个订单都有明细），直接数订单 × 客户
COUNT_SQL = text(f"SELECT COUNT(*) FROM bookings b JOIN users u ON u.user_id = b.user_id {FILTERS}")


def escape_like(value: str) -> str:
    """把用户输入里的 LIKE 通配符变成普通字符：% 匹配任意多个字符、_ 匹配一个字符，
    前面加反斜杠（MySQL 的 LIKE 默认转义符）就只代表它自己。反斜杠本身要先转义。
    ORM 的 .contains(autoescape=True) 自动做这件事（见后台航班列表）；这里是原 SQL，要自己做。"""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def build_filters(booking_status: str | None, date_from: date | None, date_to: date | None,
                  q: str | None) -> dict:
    """把地址里的筛选参数变成 SQL 的参数字典。"""
    q = q.strip() if q else None
    return {
        "status": booking_status,
        "date_from": date_from,
        # date_to 那一天的订单也要算上：条件写成「< 第二天 00:00」，而不是「<= 当天」——
        # created_at 带时分秒，<= '2026-11-05' 只到 11 月 5 日 00:00:00，当天白天的订单会漏掉
        "date_end": date_to + timedelta(days=1) if date_to else None,
        # 模糊搜索：前后加 %，匹配「包含」这段文字的订单号或姓名；MySQL 默认比较不分大小写
        "q": f"%{escape_like(q)}%" if q else None,
    }


# =====================================================================
# 列表、详情、改状态
# =====================================================================

async def list_bookings(db: AsyncSession, filters: dict, page: int, size: int) -> dict:
    """订单列表，新的在前，分页。"""
    total = await db.scalar(COUNT_SQL, filters)
    rows = (await db.execute(PAGE_SQL, {**filters, "limit": size, "offset": (page - 1) * size})).all()
    return {"items": rows, "total": total, "page": page, "size": size}


async def get_booking(db: AsyncSession, admin: User, booking_id: int) -> dict:
    """后台订单详情 = 客户看到的详情 + 客户信息。"""
    # 管理员身份调用，get_booking_detail 不检查订单归属；订单不存在时它返回 404
    detail = await booking_service.get_booking_detail(db, admin, booking_id)
    # 上一步已经查过这个订单，它在会话的缓存（identity map）里，db.get 直接从缓存拿，不会再查数据库
    booking = await db.get(Booking, booking_id)
    customer = await db.get(User, booking.user_id)
    return {**detail, "customer": customer}


async def set_booking_status(db: AsyncSession, booking_id: int, new_status: str) -> None:
    """改订单状态（confirmed 或 completed）。能不能这样改，全由触发器 trg_bookings_before_update 判断：
      pending → confirmed：可以（客户线下转账，管理员手动确认收款）
      confirmed → completed：可以（之后客户就能评价这个订单里的套餐）
      其他变化（如 pending → completed、cancelled → confirmed）：1644 → 409，
        detail 是触发器写的 "Booking status cannot change from pending to completed"
    """
    booking = await get_or_404(db, Booking, booking_id, "Booking")
    booking.status = new_status
    await db.commit()


# =====================================================================
# 导出 CSV
# =====================================================================

CSV_HEADER = ["Booking code", "Booked at", "Customer", "Email", "Status", "Total (IDR)",
              "Items", "Trip start", "Trip end"]


def csv_cell(value):
    """防止「CSV 注入」。

    Excel 打开 CSV 时，会把 = + - @（以及制表符、回车）开头的单元格当成公式执行。
    客户姓名是客户自己注册时填的，有人故意把名字写成 =HYPERLINK("http://坏网站", "点我")，
    管理员一打开导出的文件就可能中招。在这种值前面加一个单引号，Excel 就把它当普通文字显示。
    """
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


async def export_bookings_csv(db: AsyncSession, filters: dict) -> str:
    """按当前筛选条件导出全部订单（不分页），返回 CSV 文件的文字内容。"""
    rows = (await db.execute(EXPORT_SQL, filters)).all()

    # io.StringIO：内存里的「文件」，csv.writer 往里写，最后 getvalue() 取出全部文字，不用真的建文件
    buffer = io.StringIO()
    writer = csv.writer(buffer)  # csv 模块负责加引号：值里有逗号、引号、换行时自动用双引号包起来
    writer.writerow(CSV_HEADER)
    for r in rows:
        writer.writerow([csv_cell(v) for v in (
            r.booking_code,
            r.created_at.strftime("%Y-%m-%d %H:%M"),
            r.customer_name,
            r.customer_email,
            r.status,
            r.total_amount,                  # Decimal 写出来是 25500000.00，Excel 能当数字算
            r.item_types.replace(",", " + "),  # "flight,hotel" → "flight + hotel"，读起来更清楚
            r.trip_start,
            r.trip_end,
        )])

    # 开头加 ﻿（UTF-8 的 BOM 标记）：没有它，Excel 会用系统默认编码打开，
    # 名字里的非英文字符（如 Müller、王）会变成乱码
    return "﻿" + buffer.getvalue()
