# =====================================================================
# models/user.py —— users 表的 ORM 模型
#
# ORM 模型 = 用一个 Python 类描述一张已经存在的表：类名对应表，类属性对应列。
# 有了它就能用 Python 写查询，例如
#   await db.get(User, 2)                                          按主键查一行
#   await db.scalar(select(User).where(User.email == "a@b.com"))   按条件查一行
# 查出来的是 User 对象，用 user.full_name 取值，不用自己拼 SQL、也不用按下标取列。
#
# 字段和 database/01_schema.sql 里的 CREATE TABLE users 一一对应。改表结构时两边要一起改。
# =====================================================================

from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    # 对应数据库里的哪张表
    __tablename__ = "users"

    # Mapped[类型] 写的是「在 Python 里这一列是什么类型」，mapped_column(...) 写的是「在数据库里这一列的细节」。
    # SQLAlchemy 能从 Mapped[...] 推断出大部分信息，所以 mapped_column 里只写推断不出来的部分。

    # 主键，INT AUTO_INCREMENT：新增用户时不用填，MySQL 自动分配
    user_id: Mapped[int] = mapped_column(primary_key=True)
    # VARCHAR(100)，表上有唯一约束 uq_users_email；重复注册时 MySQL 报 1062，由 core/errors.py 翻译成 409
    email: Mapped[str] = mapped_column(String(100), unique=True)
    # bcrypt 哈希值，形如 $2b$12$...，永远不存明文密码；生成和校验见 core/security.py
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    # str | None 表示这一列可以是 NULL（电话可以不填）；没写 | None 的列都是 NOT NULL
    phone: Mapped[str | None] = mapped_column(String(20))
    # ENUM('customer', 'admin')：只能是这两个值之一。default 是 Python 这边新建对象时的默认值
    role: Mapped[str] = mapped_column(Enum("customer", "admin"), default="customer")
    # BOOLEAN 在 MySQL 里其实是 TINYINT(1)，SQLAlchemy 会自动转成 True / False
    is_active: Mapped[bool] = mapped_column(default=True)
    # server_default=func.now()：插入时不传这一列，由 MySQL 自己填当前时间（对应 DEFAULT CURRENT_TIMESTAMP）。
    # 因为值是 MySQL 填的，刚插入的对象上这一列是空的，要读就先 await db.refresh(user)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # 以后写订单模块时，在这里加一行关系，就能用 user.bookings 拿到这个用户的全部订单：
    #   bookings: Mapped[list["Booking"]] = relationship(back_populates="user")
