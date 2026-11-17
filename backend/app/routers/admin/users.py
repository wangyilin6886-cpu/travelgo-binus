# =====================================================================
# routers/admin/users.py —— 后台：用户管理（页面 views/admin/Users.vue、UserDetail.vue）
#
# 地址前缀 /api/admin/users。管理员权限在总路由上统一检查（routers/admin/__init__.py）。
# 逻辑在 services/admin_user_service.py。
# 注意和 routers/users.py 的区别：那个是用户改自己的资料（/api/users/me），这个是管理员管所有用户。
# =====================================================================

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.deps import DB, AdminUser
from app.schemas.admin import ActiveIn, AdminUserDetail, AdminUserItem
from app.schemas.common import Page, PageNo, PageSize
from app.services import admin_user_service

router = APIRouter(prefix="/users", tags=["admin: users"])


@router.get("", response_model=Page[AdminUserItem])
async def list_users(
    db: DB,
    q: Annotated[str | None, Query(max_length=100)] = None,  # 按姓名或邮箱模糊搜索
    page: PageNo = 1,
    size: PageSize = 20,
):
    """用户列表，每人带订单数，分页。"""
    return await admin_user_service.list_users(db, q, page, size)


@router.get("/{user_id}", response_model=AdminUserDetail)
async def get_user(user_id: int, db: DB):
    """用户详情和全部订单（新的在前）。"""
    return await admin_user_service.get_user(db, user_id)


@router.patch("/{user_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_user_status(user_id: int, data: ActiveIn, admin: AdminUser, db: DB):
    """停用或启用账号，成功 204。停用自己 400。

    要知道「当前是哪个管理员」才能判断是不是在停用自己，所以参数里写 admin: AdminUser。
    总路由上已经执行过 require_admin，这里 FastAPI 直接用缓存的结果，不会再查一次数据库。
    """
    await admin_user_service.set_user_active(db, admin, user_id, data.is_active)
