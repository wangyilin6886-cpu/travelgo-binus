# =====================================================================
# routers/auth.py —— 注册、登录、查看当前用户
#
# 对应开发文档第 8 节「认证与个人资料」的前三个接口，前端调用方在 frontend/src/api/auth.js。
# 这个模块的逻辑都很短，没有多表事务，所以直接写在路由里，不单独写 services/。
#
# APIRouter：一组接口的集合。prefix 是这组接口共用的地址前缀，
#   下面写 @router.post("/login")，实际地址就是 /api/auth/login。
# tags：在 /docs 页面里按这个名字分组显示。
# 写好后要在 main.py 里 app.include_router(auth.router)，这些接口才会生效。
# =====================================================================

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DB, CurrentUser
from app.core.security import create_token, hash_password, verify_password
from app.models import User
from app.schemas.user import LoginIn, LoginOut, RegisterIn, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


# response_model=UserOut：返回的对象按 UserOut 过滤字段后再转 JSON（password_hash 不会被返回）
# status_code=201：「创建成功」。默认是 200，新建了资源的接口按惯例用 201
@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterIn, db: DB):
    """注册客户账号。注册成功后前端会接着调用登录接口，所以这里只返回用户，不发令牌。"""
    # 参数 data: RegisterIn —— 能执行到这里，说明 FastAPI 已经按 RegisterIn 校验过请求体：
    # 邮箱格式对、密码 8–64 位、姓名不为空。data.email 这样取值。

    # 邮箱已注册：先查一次，给出明确的提示。
    # 其实不查的话，插入时 MySQL 也会因为唯一约束报 1062，被 core/errors.py 翻译成
    # 409 "This value already exists"——不会出错，只是提示太笼统。这就是「全局处理管一般情况，
    # 本地处理管例外」：这里想给更具体的话，就自己先判断。
    # select(User.user_id)：只查 user_id 一列，够判断「有没有」就行，不用把整行取回来
    exists = await db.scalar(select(User.user_id).where(User.email == data.email))
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "This email is already registered")

    user = User(
        email=data.email,
        password_hash=await hash_password(data.password),  # 只存哈希，明文密码到此为止
        full_name=data.full_name,
        phone=data.phone,
        # role 不让前端传：注册的永远是客户（模型里 default="customer"）。
        # 如果请求体里能传 role，任何人都能给自己注册一个管理员账号
    )
    # add：把新对象交给会话，此时还没发 SQL（会话关了 autoflush，见 core/database.py）
    db.add(user)
    # commit：发出 INSERT 并提交。万一两个人同时用同一个邮箱注册，上面的检查都通过了，
    # 后提交的那个会在这里碰上唯一约束 1062，仍然由 errors.py 返回 409，数据不会重复
    await db.commit()
    # 提交后 user.user_id 已经是 MySQL 分配的编号，role 是 'customer'，可以直接返回
    return user


@router.post("/login", response_model=LoginOut)
async def login(data: LoginIn, db: DB):
    """登录：校验邮箱和密码，成功后返回令牌和用户信息。"""
    # db.scalar(select(...))：执行查询，取第一行第一列——这里就是一个 User 对象；查不到是 None
    user = await db.scalar(select(User).where(User.email == data.email))

    # 邮箱不存在、密码不对，返回同一句话，不告诉对方是哪一个错了。
    # 否则别人可以拿一批邮箱来试，从提示里分辨出哪些邮箱在系统里注册过。
    # `or` 的短路：user 是 None 时，后半句（校验密码）不会执行，也就不会去读 None.password_hash
    if user is None or not await verify_password(data.password, user.password_hash):
        # 401：身份没验证通过。前端 http.js 对登录接口的 401 只弹提示，不会跳转
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email or password is incorrect")

    # 停用检查放在密码校验之后：只有知道正确密码的人，才能得知「这个账号被停用了」
    if not user.is_active:
        # 403：知道你是谁了（密码对），但不允许你登录
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account has been disabled")

    # 返回普通 dict 也可以：FastAPI 按 LoginOut 校验并转换，user 字段会再按 UserOut 过滤
    return {"access_token": create_token(user), "token_type": "bearer", "user": user}


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    """当前登录的用户。个人资料页打开时调用，取最新的姓名和电话。"""
    # CurrentUser 已经完成了全部工作（取令牌、验签名、查数据库、检查停用，见 core/deps.py），
    # 这里只需要把它返回
    return user
