# =====================================================================
# routers/users.py —— 修改自己的资料和密码
#
# 对应开发文档第 8 节「认证与个人资料」的后两个接口，前端调用方在 frontend/src/api/auth.js，
# 页面是 views/customer/Profile.vue。客户和管理员都能用（只要登录）。
#
# 地址里用 /me 而不是 /{user_id}：要改的永远是「令牌对应的那个人」，
# 前端没机会传别人的编号进来，也就不用再检查「这是不是你自己」。
# =====================================================================

from fastapi import APIRouter, HTTPException, status

from app.core.deps import DB, CurrentUser
from app.core.security import hash_password, verify_password
from app.schemas.user import PasswordChange, ProfileUpdate, UserOut

router = APIRouter(prefix="/api/users", tags=["users"])


@router.put("/me", response_model=UserOut)
async def update_me(data: ProfileUpdate, user: CurrentUser, db: DB):
    """修改自己的姓名和电话，返回修改后的用户对象（前端用它更新导航栏上的名字）。"""
    # 为什么直接改 user 的属性、再 commit 就能保存？
    # FastAPI 在同一个请求里会「缓存」依赖：CurrentUser 内部用的 db 和这里参数里的 db
    # 是同一个会话。user 是这个会话查出来的，会话一直在跟踪它，
    # 改了属性，commit 时会话发现有变化，自动发出 UPDATE users SET ... WHERE user_id = ...
    user.full_name = data.full_name
    user.phone = data.phone
    await db.commit()
    return user


# status_code=204：成功但没有内容要返回。前端只需要知道「改好了」
@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(data: PasswordChange, user: CurrentUser, db: DB):
    """修改密码：先核对旧密码，再保存新密码的哈希。"""
    # 已经登录了为什么还要旧密码？防止别人趁你离开电脑时，用你没退出的登录状态把密码改掉
    if not await verify_password(data.old_password, user.password_hash):
        # 必须是 400 不能是 401：前端 http.js 收到 401 会当成「登录过期」，
        # 清掉登录状态并跳回登录页——用户只是输错了旧密码，不该被踢下线
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")

    user.password_hash = await hash_password(data.new_password)
    await db.commit()
    # 没有 return：204 的响应没有内容
    # 注意：改密码后，之前发出的令牌在过期前仍然有效（JWT 的特点：服务器不保存令牌，没法单独作废）。
    # 课程项目接受这一点；要做到「改密码后其他设备全部下线」，需要在 users 表里加一个版本号放进令牌里比对
