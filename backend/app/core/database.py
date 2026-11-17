# =====================================================================
# core/database.py —— 数据库连接
#
# 这里准备三样东西，其他文件都从这里 import：
#   engine        连接池：程序启动时创建，里面保存着若干条到 MySQL 的连接，反复借用，不用每次重新连
#   SessionLocal  会话工厂：每个请求用它开一个会话（AsyncSession），通过会话做查询、增删改、提交
#   Base          所有 ORM 模型（app/models/ 里的类）的父类
#   get_db        FastAPI 的依赖：给每个请求提供一个会话，请求结束自动关掉
#
# 全部是异步写法：等 MySQL 返回结果的时候，服务器可以先去处理别的请求，
# 所以所有数据库操作前面都要写 await（见开发文档第 7 节「ORM 约定」）。
# =====================================================================

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

engine = create_async_engine(
    # 地址开头必须是 mysql+aiomysql://，表示用 aiomysql 这个异步驱动；
    # 写成 mysql+pymysql:// 会报 "The asyncio extension requires an async driver"
    settings.database_url,

    # 事务隔离级别用 READ COMMITTED（MySQL 默认是 REPEATABLE READ）。
    # 酒店房间的触发器要逐晚统计「别的订单已经订了几间」。在默认级别下，
    # 两个同时进行的下单各自只能看到事务开始时的旧数据，会把最后一间房卖两次；
    # READ COMMITTED 下第二个下单能看到第一个刚提交的订单，被触发器拒绝。详见文档第 6 节。
    isolation_level="READ COMMITTED",

    # 每次从连接池借连接前先 ping 一下 MySQL。连接放久了可能被 MySQL 断开，
    # 不检查的话第一个请求会报 "MySQL server has gone away"
    pool_pre_ping=True,

    # 改成 True，终端会打印 ORM 发出的每一条 SQL，排查问题时很有用；平时关掉免得刷屏
    echo=False,
)

SessionLocal = async_sessionmaker(
    engine,
    # 关掉自动 flush：INSERT/UPDATE 只在我们自己调用 flush() 或 commit() 时才发给 MySQL，
    # 这样触发器报错只会出现在这两处，好定位，也方便在 services 里统一 rollback
    autoflush=False,
    # commit 之后对象上的值不作废，还能直接读（比如提交后返回 booking.booking_code）。
    # 如果作废了，再读就要重新查数据库，而异步会话里这种「偷偷查一次」会报 MissingGreenlet。
    # 注意：触发器改过的列（剩余座位、付款后的订单状态）内存里还是旧值，要新值就 await db.refresh(obj)
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """所有 ORM 模型的父类。模型只「映射」database/01_schema.sql 已经建好的表，
    不调用 Base.metadata.create_all()——表结构以 SQL 脚本为准。"""
    pass


async def get_db():
    """FastAPI 依赖：每个请求一个会话。

    路由函数参数里写 db: DB（DB 定义在 core/deps.py），FastAPI 就会调用这个函数，
    把 yield 出来的会话传进去；请求处理完，再回到这里执行 async with 的收尾。
    """
    async with SessionLocal() as db:
        # 离开 async with 时会话自动关闭：连接还回连接池，没有 commit 的改动全部回滚。
        # 所以请求中途出错时，不会留下写了一半的数据
        yield db
