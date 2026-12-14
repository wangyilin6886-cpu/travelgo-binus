
from app.core.database import Database


async def paginate(db: Database, sql: str, params: dict, page: int, size: int) -> dict:
    total = await db.fetch_value(f"SELECT COUNT(*) AS total FROM ({sql}) AS t", params)

    rows = await db.fetch_all(f"{sql} LIMIT %(limit)s OFFSET %(offset)s",
                              {**params, "limit": size, "offset": (page - 1) * size})

    return {"items": rows, "total": total, "page": page, "size": size}
