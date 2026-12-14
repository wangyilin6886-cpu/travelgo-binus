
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
    q: Annotated[str | None, Query(max_length=100)] = None,
    page: PageNo = 1,
    size: PageSize = 20,
):
    return await admin_user_service.list_users(db, q, page, size)


@router.get("/{user_id}", response_model=AdminUserDetail)
async def get_user(user_id: int, db: DB):
    return await admin_user_service.get_user(db, user_id)


@router.patch("/{user_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_user_status(user_id: int, data: ActiveIn, admin: AdminUser, db: DB):
    await admin_user_service.set_user_active(db, admin, user_id, data.is_active)
