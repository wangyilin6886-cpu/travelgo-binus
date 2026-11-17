# =====================================================================
# schemas/common.py —— 各模块共用的字段类型和分页格式
# =====================================================================

from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel, PlainSerializer

# ---------- 金额、评分：Python 里是 Decimal，JSON 里是数字 ----------
# 数据库的 DECIMAL 读出来是 Python 的 Decimal（精确小数，算钱不会有误差）。
# 但 Pydantic 默认把 Decimal 输出成字符串 "6500000.00"，前端还得自己转数字。
# PlainSerializer(float, ..., when_used="json")：只在转 JSON 时把它变成数字 6500000.0；
# 在 Python 里计算时仍然是 Decimal。
Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
# 平均分（DECIMAL(3,1)，如 4.5）同样处理
Rating = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


# ---------- 分页 ----------
# 所有分页接口统一返回 {"items": [...], "total": 135, "page": 1, "size": 20}（开发文档第 8 节）。
# Generic[T] 让它成为「泛型」：Page[PackageCard] 表示 items 里每一项都是 PackageCard，
# Page[ReviewOut] 表示每一项是 ReviewOut。同一个类，套不同的内容。
T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]  # 这一页的数据
    total: int      # 符合条件的总条数（不是这一页的条数），前端用它算一共几页
    page: int       # 第几页，从 1 开始
    size: int       # 每页几条


# 分页接口的两个查询参数，路由里写 page: PageNo = 1, size: PageSize = 20。
# 页码从 1 开始；每页最多 100 条，防止有人一次要一百万条把服务器拖垮
PageNo = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]
