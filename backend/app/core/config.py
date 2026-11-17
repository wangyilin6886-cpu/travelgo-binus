# =====================================================================
# core/config.py —— 读取配置
#
# 数据库地址、JWT 密钥这类「每台电脑不一样、或者不能公开」的值，不写死在代码里，
# 而是放在 backend/.env 文件里（.env 不提交到 git，只提交模板 .env.example）。
# 这里用 pydantic-settings 把 .env 读进来，变成一个有类型的 settings 对象，
# 其他文件统一写 from app.core.config import settings，再用 settings.database_url 取值。
#
# 读取规则：类里的字段名不分大小写地对应 .env 里的变量名，
#   database_url  ←  DATABASE_URL=...
# 系统环境变量里如果也有同名变量，环境变量优先于 .env。
# =====================================================================

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # env_file=".env" 是相对「启动命令所在的目录」找的，所以 uvicorn 要在 backend/ 目录下启动
    model_config = SettingsConfigDict(env_file=".env")

    # 没有默认值的字段是必填的：.env 里缺了，程序一启动就报错，不会带着错误配置跑下去
    database_url: str  # 例：mysql+aiomysql://travelgo_app:travelgo123@localhost:3306/travelgo?charset=utf8mb4
    jwt_secret: str    # 给登录令牌签名用的密钥，至少 32 个字符；泄露了别人就能伪造任何人的令牌

    # 有默认值的字段：.env 里不写就用这里的值
    jwt_expire_minutes: int = 1440        # 令牌有效期，1440 分钟 = 1 天，过期后要重新登录
    upload_dir: str = "static/uploads"    # 后台上传的图片存放的目录


# 程序启动时只创建一次，之后所有地方 import 的都是这同一个对象
settings = Settings()
