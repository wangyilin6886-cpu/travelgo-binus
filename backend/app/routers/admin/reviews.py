# =====================================================================
# routers/admin/reviews.py —— 后台：评价管理（页面 views/admin/Reviews.vue）
#
# 地址前缀 /api/admin/reviews。管理员权限在总路由上统一检查（routers/admin/__init__.py）。
# 逻辑在 services/admin_review_service.py。
# 注意和 routers/reviews.py 的区别：那个是客户写评价（POST /api/reviews），这个是管理员查看和删除。
# =====================================================================

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.deps import DB
from app.schemas.admin import AdminReviewItem
from app.schemas.common import Page, PageNo, PageSize
from app.services import admin_review_service

router = APIRouter(prefix="/reviews", tags=["admin: reviews"])


@router.get("", response_model=Page[AdminReviewItem])
async def list_reviews(
    db: DB,
    package_id: int | None = None,                                    # 只看某个套餐的评价
    rating: Annotated[int | None, Query(ge=1, le=5)] = None,          # 只看某个星级
    page: PageNo = 1,
    size: PageSize = 20,
):
    """评价列表，新的在前，分页。"""
    return await admin_review_service.list_reviews(db, package_id, rating, page, size)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(review_id: int, db: DB):
    """删除一条评价，成功 204。套餐的平均分会自动更新（视图实时计算）。"""
    await admin_review_service.delete_review(db, review_id)
