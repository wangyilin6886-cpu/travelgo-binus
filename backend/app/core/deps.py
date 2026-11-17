# =====================================================================
# core/deps.py —— 路由函数常用的依赖（Depends）
#
# FastAPI 的「依赖注入」：路由函数的参数如果标注了 Depends(某函数)，
# FastAPI 会在执行路由前先调用那个函数，把返回值作为参数传进来；那个函数抛出 HTTPException，
# 请求就直接以这个错误结束，路由函数根本不会执行。
#
# 这里准备好三个「类型别名」，路由里直接写在参数上就行：
#   db: DB             拿到本次请求的数据库会话
#   user: CurrentUser  要求登录，拿到当前用户；没登录返回 401
#   admin: AdminUser   要求管理员；客户访问返回 403
# 例：
#   @router.get("/api/bookings/my")
#   async def my_bookings(user: CurrentUser, db: DB): ...
#
# 前端的路由守卫只是让界面友好，可以被用户绕过；真正的权限检查就在这里。
# =====================================================================

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models import User

# Annotated[类型, Depends(函数)]：类型给编辑器和读代码的人看，Depends 告诉 FastAPI 去调用哪个函数
DB = Annotated[AsyncSession, Depends(get_db)]

# HTTPBearer 负责从请求头 Authorization: Bearer <令牌> 里取出令牌。
# auto_error=False：没带令牌时不让它自己报错（它默认报 403），而是返回 None，
# 由下面的函数统一返回 401——前端 http.js 收到 401 会自动跳回登录页。
# 它还会让 /docs 页面右上角出现 Authorize 按钮，可以填令牌测试需要登录的接口。
bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    db: DB,
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    """取出并验证令牌，返回当前登录的用户。任何一步不通过都返回 401。"""
    # 1. 请求头里没有令牌
    if cred is None:
        raise HTTPException(401, "Please log in")

    # 2. 验证签名和过期时间。伪造的、被篡改的、过期的令牌都会在这里被拒绝
    try:
        payload = decode_token(cred.credentials)
    except jwt.PyJWTError:
        raise HTTPException(401, "Login expired, please log in again")

    # 3. 令牌有效，但还要回数据库查一次：令牌发出后账号可能被删除或被管理员停用，
    #    角色也以数据库里的为准，不信令牌里写的 role
    user = await db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(401, "Account not found or disabled")
    return user


async def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    """在「已登录」的基础上，再要求是管理员。依赖可以套依赖：先跑 get_current_user，再跑这里。"""
    if user.role != "admin":
        # 403 和 401 的区别：401 是「你是谁我不知道」，403 是「知道你是谁，但你没有权限」
        raise HTTPException(403, "Admins only")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
