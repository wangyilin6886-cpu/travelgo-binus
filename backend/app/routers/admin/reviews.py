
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
    package_id: int | None = None,
    rating: Annotated[int | None, Query(ge=1, le=5)] = None,
    page: PageNo = 1,
    size: PageSize = 20,
):
    return await admin_review_service.list_reviews(db, package_id, rating, page, size)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(review_id: int, db: DB):
    await admin_review_service.delete_review(db, review_id)
