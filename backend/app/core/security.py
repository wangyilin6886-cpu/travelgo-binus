# =====================================================================
# core/security.py —— 密码哈希与登录令牌（JWT）
#
# 只放「纯工具」：给密码做哈希、校验密码、生成令牌、解析令牌。
# 「从请求里取出令牌、查出当前用户、检查是不是管理员」这些依赖放在 core/deps.py。
#
# 登录的完整流程：
#   注册  → hash_password(明文) 得到哈希值，存进 users.password_hash
#   登录  → verify_password(明文, 哈希值) 校验通过 → create_token(user) 发给前端
#   之后  → 前端每个请求带 Authorization: Bearer <令牌>，
#           deps.py 用 decode_token() 解出 user_id，再去数据库查出这个用户
# =====================================================================

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi.concurrency import run_in_threadpool

from app.core.config import settings
from app.models import User

# 签名算法：HS256 = 用同一个密钥（settings.jwt_secret）签名和验证
ALGORITHM = "HS256"


# ---------- 密码 ----------
# bcrypt 是专门为密码设计的哈希算法：故意算得很慢（每次约 0.3 秒 CPU），
# 这样就算数据库泄露，别人想挨个猜密码也要花极长时间。每次哈希还会自动加随机「盐」，
# 所以同一个密码两次哈希出来的结果不一样，但都能校验通过。
#
# 问题是：在 async def 里直接调用这种耗 CPU 的函数，这 0.3 秒里整个服务器都在算它，
# 别的请求全部卡住（异步只在「等 I/O」时能切换，算 CPU 时切换不了）。
# run_in_threadpool 把它放到另一个线程里算，当前协程 await 等结果，服务器照常处理别的请求。
# 文档实测：10 个登录同时来，放线程里共 1.4 秒；直接调用要 2.9 秒，期间其他请求也被卡住。
#
# bcrypt 只看前 72 个字节，更长的部分会被忽略（新版 bcrypt 直接报错），
# 所以注册接口会把密码长度限制在 8–64 位。

async def hash_password(password: str) -> str:
    """明文密码 → bcrypt 哈希字符串（存进数据库的就是它）。"""
    # bcrypt 只处理 bytes：.encode() 把字符串转成 bytes，结果再 .decode() 转回字符串存库
    hashed = await run_in_threadpool(bcrypt.hashpw, password.encode(), bcrypt.gensalt())
    return hashed.decode()


async def verify_password(password: str, password_hash: str) -> bool:
    """用户输入的明文密码和数据库里的哈希值是否匹配。"""
    # checkpw 会从哈希值里读出当初的盐，用同样的盐再算一遍，比较结果是否一致
    return await run_in_threadpool(bcrypt.checkpw, password.encode(), password_hash.encode())


# ---------- 令牌（JWT） ----------
# JWT 是一段「带签名的 JSON」，分三段用 . 连接：头部.内容.签名。
# 内容只是 base64 编码，任何人都能解开看，所以里面不放密码这类秘密；
# 但签名是用只有服务器知道的 jwt_secret 算出来的，内容被改动一个字，签名就对不上，
# decode 时会报错。所以服务器不用在数据库里存令牌，只要验签名就知道它是不是自己发的。

def create_token(user: User) -> str:
    """登录成功后生成令牌，里面写明是谁、什么角色、什么时候过期。"""
    payload = {
        "sub": str(user.user_id),  # sub = subject，令牌属于谁。PyJWT 要求它是字符串
        "role": user.role,         # 前端可以直接读出角色；后端仍以数据库里的 role 为准（见 deps.py）
        # exp = expiration，过期时间。PyJWT 解码时会自动检查，过期了就报错
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    """验证令牌并取出内容。签名不对、格式不对或已过期时抛出 jwt.PyJWTError。"""
    # algorithms 必须明确写出允许的算法，防止有人伪造一个声称「不需要签名」的令牌
    return jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
