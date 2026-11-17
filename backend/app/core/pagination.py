# =====================================================================
# core/pagination.py —— 通用分页
#
# 分页接口要返回两样东西：这一页的数据，以及符合条件的总条数（前端靠它算一共几页）。
# 所以同样的筛选条件要查两次：一次 COUNT(*) 数总数，一次加 LIMIT / OFFSET 取这一页。
# 每个列表接口都这样写会很重复，这里写成一个函数，传入「已经加好筛选和排序的查询」就行。
# 前台的套餐列表、评价列表，以及后台的各种列表都用它。
# =====================================================================

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession


async def paginate(db: AsyncSession, stmt: Select, page: int, size: int) -> dict:
    """执行分页查询，返回 {"items", "total", "page", "size"}，正好对应 schemas/common.py 的 Page。

    stmt：完整的查询（筛选条件、排序都已加好），这里只负责数总数、截取其中一页。
    """
    # 1. 总条数。把原查询当成子查询包起来再数：
    #      SELECT count(*) FROM (原查询) AS anon_1
    #    这样不管原查询里有 JOIN、WHERE 还是 GROUP BY，数出来的都是「结果有几行」。
    #    order_by(None) 去掉排序：只是数行数，排序没有意义，去掉能让 MySQL 少做点事
    total = await db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))

    # 2. 这一页的数据。LIMIT 取几条，OFFSET 跳过前面几条：
    #    第 1 页跳过 0 条，第 2 页跳过 size 条，第 page 页跳过 (page - 1) × size 条
    rows = (await db.execute(stmt.limit(size).offset((page - 1) * size))).all()

    return {"items": rows, "total": total, "page": page, "size": size}
