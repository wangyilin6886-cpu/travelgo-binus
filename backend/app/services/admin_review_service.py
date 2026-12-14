
from app.core.database import Database
from app.core.pagination import paginate
from app.services.crud import get_or_404


async def list_reviews(db: Database, package_id: int | None, rating: int | None, page: int, size: int) -> dict:
    where = []
    if package_id:
        where.append("r.package_id = %(package_id)s")
    if rating:
        where.append("r.rating = %(rating)s")
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""

    sql = f"""
        SELECT r.review_id, r.package_id, p.title AS package_title,
               r.user_id, u.full_name, r.rating, r.comment, r.created_at
          FROM reviews r
          JOIN tour_packages p ON p.package_id = r.package_id
          JOIN users u         ON u.user_id = r.user_id
         {where_sql}
         ORDER BY r.created_at DESC, r.review_id DESC
    """
    return await paginate(db, sql, {"package_id": package_id, "rating": rating}, page, size)


async def delete_review(db: Database, review_id: int) -> None:
    await get_or_404(db, "reviews", review_id, "Review")
    await db.execute("DELETE FROM reviews WHERE review_id = %(id)s", {"id": review_id})
    await db.commit()
