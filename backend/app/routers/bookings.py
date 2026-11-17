# =====================================================================
# routers/bookings.py —— 客户的订单接口（都要登录）
#
# 对应开发文档第 8 节「客户：订单与评价」，前端调用方在 frontend/src/api/bookings.js。
# 页面：结账 Checkout.vue、我的订单 MyBookings.vue、订单详情 BookingDetail.vue。
# 逻辑都在 services/booking_service.py，这里只定义地址、参数和权限。
# =====================================================================

from typing import Annotated, Literal

from fastapi import APIRouter, Query, status

from app.core.deps import DB, CurrentUser
from app.schemas.booking import BookingCreate, BookingDetailOut, BookingOut, MyBookingItem, PaymentCreate
from app.schemas.common import Page, PageNo, PageSize
from app.services import booking_service

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
async def create_booking(data: BookingCreate, user: CurrentUser, db: DB):
    """下单：返回 201 和 pending 状态的订单。座位、名额、房间不够时 409。"""
    return await booking_service.create_booking(db, user, data)


# /my 要写在 /{booking_id} 前面，否则 "my" 会被当成订单编号，转不成 int 返回 422
@router.get("/my", response_model=Page[MyBookingItem])
async def my_bookings(
    user: CurrentUser,
    db: DB,
    # 参数名 status 会和上面 import 的 fastapi.status 模块重名，函数里改叫 booking_status，
    # 用 alias 告诉 FastAPI 地址里写的仍然是 ?status=…
    booking_status: Annotated[Literal["pending", "confirmed", "completed", "cancelled"] | None,
                              Query(alias="status")] = None,
    page: PageNo = 1,
    size: PageSize = 10,
):
    """我的订单（报告 Q9），新的在前，可按状态筛选。"""
    return await booking_service.my_bookings(db, user, booking_status, page, size)


@router.get("/{booking_id}", response_model=BookingDetailOut)
async def booking_detail(booking_id: int, user: CurrentUser, db: DB):
    """订单详情：本人或管理员能看，别人的订单返回 404。"""
    return await booking_service.get_booking_detail(db, user, booking_id)


@router.post("/{booking_id}/payments", response_model=BookingOut)
async def pay(booking_id: int, data: PaymentCreate, user: CurrentUser, db: DB):
    """模拟付款。成功后订单变 confirmed；失败仍是 pending，可以再付；订单不是 pending 时 409。"""
    return await booking_service.pay_booking(db, user, booking_id, data)


# 204：取消成功，没有内容要返回
@router.post("/{booking_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel(booking_id: int, user: CurrentUser, db: DB):
    """取消订单（存储过程 sp_cancel_booking）。不能取消时 409，detail 说明原因。"""
    await booking_service.cancel_booking(db, user, booking_id)
