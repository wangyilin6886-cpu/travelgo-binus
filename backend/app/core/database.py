
import asyncio
from urllib.parse import parse_qs, unquote, urlsplit

import aiomysql

from app.core.config import settings

_pool: aiomysql.Pool | None = None

_pool_lock = asyncio.Lock()


def connect_args() -> dict:
    url = urlsplit(settings.database_url)
    options = parse_qs(url.query)
    return {
        "host": url.hostname or "localhost",
        "port": url.port or 3306,
        "user": unquote(url.username or ""),
        "password": unquote(url.password or ""),
        "db": url.path.lstrip("/"),
        "charset": options.get("charset", ["utf8mb4"])[0],
    }


async def get_pool() -> aiomysql.Pool:
    global _pool
    if _pool is None:
        async with _pool_lock:
            if _pool is None:
                _pool = await aiomysql.create_pool(
                    **connect_args(),
                    minsize=1,
                    maxsize=10,
                    autocommit=False,
                    cursorclass=aiomysql.DictCursor,
                    init_command=("SET NAMES utf8mb4 COLLATE utf8mb4_0900_ai_ci, "
                                  "SESSION transaction_isolation = 'READ-COMMITTED'"),
                    pool_recycle=3600,
                )
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        await _pool.wait_closed()
        _pool = None


class Database:

    def __init__(self, conn: aiomysql.Connection):
        self.conn = conn

    async def fetch_all(self, sql: str, params: dict | None = None) -> list[dict]:
        async with self.conn.cursor() as cur:
            await cur.execute(sql, params)
            return list(await cur.fetchall())

    async def fetch_one(self, sql: str, params: dict | None = None) -> dict | None:
        async with self.conn.cursor() as cur:
            await cur.execute(sql, params)
            return await cur.fetchone()

    async def fetch_value(self, sql: str, params: dict | None = None):
        row = await self.fetch_one(sql, params)
        return None if row is None else next(iter(row.values()))

    async def execute(self, sql: str, params: dict | None = None) -> int:
        async with self.conn.cursor() as cur:
            await cur.execute(sql, params)
            return cur.rowcount

    async def insert(self, sql: str, params: dict | None = None) -> int:
        async with self.conn.cursor() as cur:
            await cur.execute(sql, params)
            return cur.lastrowid

    async def commit(self) -> None:
        await self.conn.commit()

    async def rollback(self) -> None:
        await self.conn.rollback()


async def get_db():
    pool = await get_pool()
    async with pool.acquire() as conn:
        try:
            yield Database(conn)
        finally:
            try:
                await conn.rollback()
            except Exception:
                conn.close()
