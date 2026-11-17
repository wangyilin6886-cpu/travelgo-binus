# =====================================================================
# routers/admin/bookings.py —— 后台：订单管理（页面 views/admin/Bookings.vue、BookingDetail.vue）
#
# 地址前缀 /api/admin/bookings。管理员权限在总路由上统一检查（routers/admin/__init__.py）。
# 逻辑在 services/admin_booking_service.py。
# 取消订单不在这里：前端直接调客户也用的 POST /api/bookings/{id}/cancel，管理员身份不受行程开始的限制。
# =====================================================================

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.deps import DB, AdminUser
from app.schemas.admin import AdminBookingDetail, AdminBookingItem, BookingStatusIn
from app.schemas.common import Page, PageNo, PageSize
from app.services import admin_booking_service

router = APIRouter(prefix="/bookings", tags=["admin: bookings"])


def booking_filters(
    # 参数名 status 会和 fastapi.status 模块重名，函数里叫 booking_status，地址里仍是 ?status=…
    booking_status: Annotated[Literal["pending", "confirmed", "completed", "cancelled"] | None,
                              Query(alias="status")] = None,
    date_from: date | None = None,  # 按下单日期筛选：从这一天
    date_to: date | None = None,    # 到这一天（包括这一天）
    q: Annotated[str | None, Query(max_length=100)] = None,  # 搜订单号或客户姓名
) -> dict:
    """列表和导出共用的 4 个筛选参数。

    这是一个「依赖」：路由参数写 filters: Filters，FastAPI 就先按这个函数的参数从地址里取值、校验，
    再把它的返回值传给路由。两个接口的筛选参数只在这里定义一次，不用各写一遍。
    """
    return admin_booking_service.build_filters(booking_status, date_from, date_to, q)


Filters = Annotated[dict, Depends(booking_filters)]


@router.get("", response_model=Page[AdminBookingItem])
async def list_bookings(filters: Filters, db: DB, page: PageNo = 1, size: PageSize = 20):
    """订单列表，新的在前，分页。筛选条件都可选。"""
    return await admin_booking_service.list_bookings(db, filters, page, size)


# /export.csv 要写在 /{booking_id} 前面，否则 "export.csv" 会被当成订单编号，转不成整数返回 422
@router.get("/export.csv")
async def export_bookings(filters: Filters, db: DB):
    """按当前筛选条件导出全部订单（不分页）为 CSV 文件。

    不返回 JSON，而是直接返回一个 Response：
      media_type 告诉浏览器这是 CSV 文件；
      Content-Disposition: attachment 告诉浏览器「下载保存」而不是在页面里打开，filename 是默认文件名。
    """
    content = await admin_booking_service.export_bookings_csv(db, filters)
    return Response(
        content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="bookings.csv"'},
    )


@router.get("/{booking_id}", response_model=AdminBookingDetail)
async def get_booking(booking_id: int, admin: AdminUser, db: DB):
    """订单详情：和客户看到的一样，再加上客户信息。

    这里在参数里写 admin: AdminUser，是因为要把「当前管理员」传给 get_booking_detail。
    总路由上已经执行过 require_admin，FastAPI 会直接用那次的结果，不会再查一次数据库。
    """
    return await admin_booking_service.get_booking(db, admin, booking_id)


@router.patch("/{booking_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_booking_status(booking_id: int, data: BookingStatusIn, db: DB):
    """改状态：{"status": "confirmed"} 或 {"status": "completed"}，成功 204。
    不允许的变化（例如 pending 直接改 completed）由触发器拒绝，409。"""
    await admin_booking_service.set_booking_status(db, booking_id, data.status)
