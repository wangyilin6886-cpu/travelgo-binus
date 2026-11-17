# =====================================================================
# schemas/user.py —— 认证与个人资料接口的「请求格式」和「响应格式」（Pydantic 模型）
#
# 和 models/ 的区别：
#   models/user.py   描述数据库里 users 表长什么样（给 SQLAlchemy 用）
#   schemas/user.py  描述接口收什么、回什么（给 FastAPI 用）
# 两者字段很像，但不是一回事：表里有 password_hash，接口绝不能把它返回出去；
# 注册时收的是明文 password，表里却没有这一列。所以要分开写。
#
# Pydantic 的作用：
#   请求模型（…In）：FastAPI 把请求体的 JSON 按它校验并转换。格式不对（缺字段、邮箱格式错、
#     密码太短）会自动返回 422，路由函数根本不会执行，不用自己写一堆 if。
#   响应模型（…Out）：路由 return 什么对象都行，FastAPI 只挑出这里列出的字段转成 JSON，
#     多余的字段（比如 password_hash）自动丢掉。
#
# 字段名和前端 frontend/src/api/auth.js 注释里约定的一致。
# =====================================================================

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints


# ---------- 可复用的字段类型 ----------
# Annotated[类型, 规则…]：在类型上附加校验规则，定义一次，多个模型复用

def check_bcrypt_limit(password: str) -> str:
    """bcrypt 最多处理 72 个字节，超过的话新版 bcrypt 直接报错（会变成 500）。
    max_length=64 限制的是「字符数」，而一个中文或表情符号要占 3–4 个字节，
    64 个字符仍可能超过 72 字节，所以再按字节数检查一次。"""
    if len(password.encode()) > 72:
        # 在校验函数里抛 ValueError，Pydantic 会把它变成 422 错误
        raise ValueError("Password is too long")
    return password


# 设新密码用（注册、改密码）：8–64 个字符。密码不去掉首尾空格，空格也算密码的一部分
NewPassword = Annotated[str, Field(min_length=8, max_length=64), AfterValidator(check_bcrypt_limit)]
# 校验已有密码用（登录、改密码时的旧密码）：不限最短长度，长度规则以设置时为准
CurrentPassword = Annotated[str, Field(min_length=1), AfterValidator(check_bcrypt_limit)]
# 姓名：去掉首尾空格后 1–100 个字符（对应 users.full_name VARCHAR(100) NOT NULL）
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
# 电话：可以不填（None），填了最多 20 个字符（对应 users.phone VARCHAR(20) NULL）
Phone = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)] | None


# ---------- 请求模型 ----------

class RegisterIn(BaseModel):
    """POST /api/auth/register 的请求体。"""
    # EmailStr：用 email-validator 检查邮箱格式，比如 "abc" 或 "a@b" 会被拒绝（422）
    email: EmailStr
    password: NewPassword
    full_name: FullName
    phone: Phone = None  # 不传这个字段时默认是 None


class LoginIn(BaseModel):
    """POST /api/auth/login 的请求体。"""
    # 登录不检查邮箱格式：格式不对的邮箱反正查不到用户，统一返回「邮箱或密码错误」就行
    email: str
    password: CurrentPassword


class ProfileUpdate(BaseModel):
    """PUT /api/users/me 的请求体：只能改姓名和电话；邮箱和角色不允许自己改。"""
    full_name: FullName
    phone: Phone = None


class PasswordChange(BaseModel):
    """PUT /api/users/me/password 的请求体。"""
    old_password: CurrentPassword
    new_password: NewPassword


# ---------- 响应模型 ----------

class UserOut(BaseModel):
    """「用户对象」，注册、登录、/me、修改资料都返回它。前端存进 localStorage 的就是这个。"""
    # from_attributes=True：允许直接从 ORM 对象读取字段（user.email 这种属性），
    # 不然 Pydantic 只认 dict。路由里就可以直接 return user（一个 User 模型对象）
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    email: str
    full_name: str
    phone: str | None
    role: str  # 'customer' 或 'admin'，前端靠它决定去首页还是后台
    # 注意这里没有 password_hash 和 is_active：响应模型里没列的字段，一律不会出现在返回的 JSON 里


class LoginOut(BaseModel):
    """登录成功的返回。"""
    access_token: str            # JWT 令牌，前端存进 localStorage，之后每个请求都带上
    token_type: str = "bearer"   # OAuth2 的惯例写法，表示用法是 Authorization: Bearer <令牌>
    user: UserOut                # 模型里可以嵌套模型：user 字段的格式就是上面的 UserOut
