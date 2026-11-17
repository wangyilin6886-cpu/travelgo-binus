# =====================================================================
# models/review.py —— reviews 表：客户对套餐的评价
#
# 写评价的资格（订单已完成、包含这个套餐）由触发器检查；每人每个套餐只能评一次由唯一约束保证。
# 前台查询只读它；写评价的接口在订单模块里。
# =====================================================================

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Review(Base):
    __tablename__ = "reviews"

    review_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    package_id: Mapped[int] = mapped_column(ForeignKey("tour_packages.package_id"))
    rating: Mapped[int]                                    # 1–5，CHECK 约束 chk_reviews_rating
    comment: Mapped[str | None] = mapped_column(Text)      # 可以只打分不写字
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
