# =====================================================================
# services/crud.py —— 后台各模块共用的增删改小工具
#
# 后台的增删改套路都一样：按编号取出一行（没有就 404）→ 改字段 → commit。
# 这几个函数每个后台模块都要用，放在这里，各 service 文件 import 就行。
# =====================================================================

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession


async def get_or_404(db: AsyncSession, model, obj_id: int, name: str, for_update: bool = False):
    """按主键取一行；不存在时返回 404 "<name> not found"。后台的修改、删除都先调它。

    model 传模型类本身（Destination、Airline……），不是对象，所以一个函数能给所有表用。
    db.get(模型, 主键) 就是 SELECT * FROM 表 WHERE 主键 = ?，查不到返回 None。
    for_update=True 时变成 SELECT … FOR UPDATE：读的同时锁住这一行，直到 commit 才放开，
      这期间别的事务要改这一行（或者用 FOR UPDATE 读它）都得排队等。用法见修改房型。
    """
    obj = await db.get(model, obj_id, with_for_update=for_update)
    if obj is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{name} not found")
    return obj


def apply_changes(obj, data: BaseModel) -> None:
    """把请求体的每个字段赋给 ORM 对象（PUT 整行替换）。

    model_dump() 把 Pydantic 对象变成 dict，如 {"city": "Tokyo", "country": "Japan", ...}；
    setattr(obj, "city", "Tokyo") 等于 obj.city = "Tokyo"，字段名是变量时只能这样写。
    请求模型的字段名和表的列名一模一样（开发文档第 3 节的约定），所以可以直接一一对应。
    """
    for field, value in data.model_dump().items():
        setattr(obj, field, value)


def count_text(n: int, word: str) -> str:
    """数量 + 单词，自动加复数：count_text(1, "flight") → "1 flight"，count_text(3, "flight") → "3 flights"。"""
    return f"{n} {word}" if n == 1 else f"{n} {word}s"
