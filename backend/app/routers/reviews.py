# =====================================================================
# routers/reviews.py —— 写评价（要登录）
#
# 对应开发文档第 8 节的 POST /api/reviews，页面是 views/customer/WriteReview.vue。
# 查看评价的接口在 routers/catalog.py（GET /api/packages/{id}/reviews，公开）；
# 后台删除评价在后台模块里。
# =====================================================================

from fastapi import APIRouter, status

from app.core.deps import DB, CurrentUser
from app.schemas.booking import ReviewCreate, ReviewCreated
from app.services import booking_service

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.post("", response_model=ReviewCreated, status_code=status.HTTP_201_CREATED)
async def create_review(data: ReviewCreate, user: CurrentUser, db: DB):
    """写评价。没完成过这个套餐的行程 → 409（触发器）；已经评过 → 409。"""
    return await booking_service.create_review(db, user, data)
