# =====================================================================
# services/admin_review_service.py —— 后台评价管理：列表（按套餐、星级筛选）、删除不当评价
#
# 删除评价后：
#   套餐的平均分、评价数自动变化——它们是视图 v_package_stats 每次查询时实时算的，不存在表里；
#   这位客户可以重新评价这个套餐——「每人每个套餐只能评一次」靠的是 reviews 表的唯一约束，行删了约束就不拦了。
# =====================================================================

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import paginate
from app.models import Review, TourPackage, User
from app.services.crud import get_or_404


async def list_reviews(db: AsyncSession, package_id: int | None, rating: int | None, page: int, size: int) -> dict:
    """评价列表，新的在前，分页。评价接上套餐（取名称）和用户（取姓名）。"""
    stmt = (
        select(Review.review_id, Review.package_id, TourPackage.title.label("package_title"),
               Review.user_id, User.full_name, Review.rating, Review.comment, Review.created_at)
        .join(TourPackage, TourPackage.package_id == Review.package_id)
        .join(User, User.user_id == Review.user_id)
        # .desc()：从大到小，即 SQL 的 DESC
        .order_by(Review.created_at.desc(), Review.review_id.desc())
    )
    if package_id:
        stmt = stmt.where(Review.package_id == package_id)
    if rating:
        stmt = stmt.where(Review.rating == rating)
    return await paginate(db, stmt, page, size)


async def delete_review(db: AsyncSession, review_id: int) -> None:
    review = await get_or_404(db, Review, review_id, "Review")
    await db.delete(review)
    await db.commit()
