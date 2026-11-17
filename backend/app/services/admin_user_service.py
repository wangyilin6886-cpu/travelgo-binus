# =====================================================================
# services/admin_user_service.py —— 后台用户管理：列表、详情和订单历史、停用 / 启用
#
# 停用账号的效果（不用在这里另写，现有代码已经保证了）：
#   登录时：routers/auth.py 检查 is_active，停用的账号返回 403 "This account has been disabled"；
#   已经登录的：每个请求都经过 core/deps.py 的 get_current_user，它会回数据库查 is_active，
#     停用后手里的令牌立刻失效（401），前端 http.js 收到 401 自动退回登录页。
# 用户没有删除接口：用户有订单、评价，删了历史数据就对不上了，只能停用。
# =====================================================================

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import paginate
from app.models import Booking, User
from app.services.crud import get_or_404


async def list_users(db: AsyncSession, q: str | None, page: int, size: int) -> dict:
    """用户列表（客户和管理员都在里面），每人带订单数，按编号排，分页。q 按姓名或邮箱模糊搜索。

    订单数的写法和「航空公司的航班数」一样：LEFT JOIN + COUNT(订单编号)，没下过单的用户得到 0。
    """
    stmt = (
        select(User.user_id, User.full_name, User.email, User.phone, User.role, User.is_active, User.created_at,
               func.count(Booking.booking_id).label("booking_count"))
        .outerjoin(Booking, Booking.user_id == User.user_id)
        .group_by(User.user_id)
        .order_by(User.user_id)
    )
    q = q.strip() if q else None
    if q:
        # or_：姓名包含 q 或者 邮箱包含 q；autoescape 让 % 和 _ 只代表它们自己（见后台航班列表的说明）
        stmt = stmt.where(or_(User.full_name.contains(q, autoescape=True),
                              User.email.contains(q, autoescape=True)))
    # paginate 数总条数时，把整条查询（含 GROUP BY）当子查询再 COUNT，得到的是用户数，不是订单数
    return await paginate(db, stmt, page, size)


async def get_user(db: AsyncSession, user_id: int) -> dict:
    """用户详情 + 全部订单，新的在前。写法和后台酒店详情一样：先查主体，再查子表，拼成字典。"""
    row = (await db.execute(
        select(User.user_id, User.full_name, User.email, User.phone, User.role, User.is_active, User.created_at)
        .where(User.user_id == user_id)
    )).one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    bookings = (await db.scalars(
        select(Booking).where(Booking.user_id == user_id).order_by(Booking.created_at.desc(), Booking.booking_id.desc())
    )).all()
    return {**row._mapping, "bookings": bookings}


async def set_user_active(db: AsyncSession, admin: User, user_id: int, is_active: bool) -> None:
    """停用或启用账号。管理员不能停用自己：停用后自己马上被踢出后台，如果他是唯一的管理员，就再也没人能进后台了。"""
    if user_id == admin.user_id and not is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own account")
    user = await get_or_404(db, User, user_id, "User")
    user.is_active = is_active
    await db.commit()
