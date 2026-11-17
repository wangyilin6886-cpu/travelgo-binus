# =====================================================================
# core/errors.py —— 把 MySQL 的报错统一翻译成 HTTP 错误
#
# 库存、订单状态、付款、评价资格这些规则写在数据库的触发器和约束里（开发文档第 6 节）。
# 规则被违反时，MySQL 会报一个带编号的错误，SQLAlchemy 把它包装成 DBAPIError 抛出来。
# 如果没人处理，FastAPI 会返回 500 "Internal Server Error"，前端只能显示「出错了」。
#
# 这里注册一个全局的异常处理器：任何路由里冒出来的 DBAPIError 都会被它接住，
# 按 MySQL 错误编号换成合适的 HTTP 状态码，返回 {"detail": "给用户看的英文提示"}。
# 所以路由和服务里不用到处写 try/except，前端 http.js 直接把 detail 弹给用户。
# =====================================================================

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

# MySQL 错误编号 → (HTTP 状态码, 给用户看的提示)。提示写 None 表示直接用 MySQL 自己的报错文字
MYSQL_ERRORS = {
    # 触发器或存储过程里的 SIGNAL SQLSTATE '45000'。报错文字就是我们在 04_triggers.sql、
    # 05_procedures.sql 里写的 MESSAGE_TEXT（如 "Not enough seats left on this flight"），本来就是给用户看的
    1644: (409, None),
    # 违反唯一约束：邮箱已注册、同一个人重复评价同一个套餐、同一订单订了同一航班两次
    1062: (409, "This value already exists"),
    # 外键错误，每种有两个编号：MySQL 只对「有权查看外键细节」的账号报 1451 / 1452（报错里带外键名），
    # 对后端用的 travelgo_app 这种普通账号报 1217 / 1216（报错里不带细节）。两套意思一样，都要列上。
    # 删除被外键引用的行：比如删有订单的航班、删有酒店的目的地
    1451: (409, "This record is used by other data and cannot be deleted; deactivate it instead"),
    1217: (409, "This record is used by other data and cannot be deleted; deactivate it instead"),
    # 插入或修改时引用了不存在的行：比如新增航班时 origin_id 填了不存在的编号
    1452: (400, "A referenced record does not exist"),
    1216: (400, "A referenced record does not exist"),
    # 违反 CHECK 约束。MySQL 的原文是 "Check constraint 'chk_xxx' is violated."，
    # 用户看不懂，下面按约束名换成 CHECK_MESSAGES 里的提示
    3819: (400, None),
    # 死锁：两个事务互相等对方的锁，MySQL 选一个回滚。下单时按 id 排序加锁已经尽量避免了
    1213: (409, "Please try again"),
    # 等锁超时：别的事务长时间占着同一行
    1205: (409, "Please try again"),
}

# CHECK 约束名 → 提示。约束名来自 database/01_schema.sql；没列出来的约束就显示 MySQL 原文
CHECK_MESSAGES = {
    "chk_flights_time": "Arrival must be after departure",
    "chk_flights_route": "Origin and destination must be different",
    "chk_flights_price": "Price must be greater than 0",
    "chk_flights_seats": "Total seats cannot be lower than the seats already sold",
    "chk_hotels_star": "Star rating must be between 1 and 5",
    "chk_room_types_capacity": "Room capacity must be at least 1",
    "chk_room_types_price": "Price per night must be greater than 0",
    "chk_room_types_rooms": "Total rooms must be at least 1",
    "chk_tour_packages_duration": "Duration must be at least 1 day",
    "chk_tour_packages_price": "Price must be greater than 0",
    "chk_schedules_dates": "End date cannot be before start date",
    "chk_schedules_slots": "Total slots cannot be lower than the slots already sold",
    "chk_hb_dates": "Check-out must be after check-in",
    "chk_reviews_rating": "Rating must be between 1 and 5",
}


def register_error_handlers(app: FastAPI) -> None:
    """在 main.py 里调用一次，把下面的处理器挂到 app 上。"""

    # 装饰器的意思：以后任何地方抛出 DBAPIError（包括它的子类 IntegrityError 等），都交给这个函数处理
    @app.exception_handler(DBAPIError)
    async def mysql_error(request: Request, exc: DBAPIError):
        # exc.orig 是驱动抛出的原始错误，它的 args 是 (错误编号, 报错文字)，例如
        #   (1644, 'Not enough seats left on this flight')
        # 后面拼上 (None, None) 再取前两个，是为了 args 不足两个时也不会报下标越界
        errno, text = (exc.orig.args + (None, None))[:2] if exc.orig else (None, None)

        # 不认识的错误编号（比如连不上数据库、SQL 写错了）一律 500：这是程序的问题，不是用户的问题
        status, message = MYSQL_ERRORS.get(errno, (500, "Database error"))

        if errno == 3819:
            # 在报错文字里找约束名，找到第一个就用它的提示；都找不到就用 MySQL 原文。
            # next(生成器, 默认值)：取生成器的第一个结果，没有结果时返回默认值
            message = next((m for name, m in CHECK_MESSAGES.items() if name in str(text)), text)

        # mysql_errno 一起返回，方便前端或测试区分是哪种错误；前端界面只显示 detail
        return JSONResponse(status_code=status, content={"detail": message or text, "mysql_errno": errno})
