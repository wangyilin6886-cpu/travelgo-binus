# =====================================================================
# main.py —— 后端入口：创建 FastAPI 应用，把各部分组装起来
#
# 启动（在 backend/ 目录下，先激活虚拟环境）：
#   uvicorn app.main:app --reload --port 8000
# app.main:app 的意思是「app/main.py 这个文件里名叫 app 的对象」；
# --reload：改了代码自动重启，开发时用。
# 启动后打开 http://localhost:8000/docs，能看到自动生成的接口文档就是成功了。
#
# 这个文件只负责组装，不写业务：
#   1. 创建 app，设置启动和关闭时要做的事（lifespan）
#   2. 注册全局错误处理（core/errors.py）
#   3. 挂上各模块的路由（routers/ 写好一个就在这里加一行）
#   4. 提供上传图片的静态文件访问
# =====================================================================

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import engine
from app.core.errors import register_error_handlers
from app.routers import admin, auth, bookings, catalog, reviews, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用的生命周期：yield 之前的代码在服务器启动时执行，yield 之后的在关闭时执行。"""
    yield                   # 服务器在这里运行，处理请求
    await engine.dispose()  # 关闭时把连接池里的 MySQL 连接逐个正常断开，不让 MySQL 那边留下半断的连接


app = FastAPI(title="TravelGo API", lifespan=lifespan)

# 让 MySQL 的报错（触发器拒绝、唯一约束冲突等）变成 409/400 + {"detail": ...}
register_error_handlers(app)

# ---------- 路由 ----------
# 每写好 routers/ 里的一个模块，就在文件开头 import，再在这里挂上。
# 不 include 的话，那个文件里的接口就不存在，访问会返回 404
app.include_router(auth.router)   # /api/auth/register、/api/auth/login、/api/auth/me
app.include_router(users.router)  # /api/users/me、/api/users/me/password
app.include_router(catalog.router)  # 前台查询：/api/destinations、/api/flights、/api/hotels、/api/packages ……
app.include_router(bookings.router)  # 订单：下单、我的订单、详情、付款、取消
app.include_router(reviews.router)   # 写评价
app.include_router(admin.router)     # 后台 /api/admin/…：全部要求管理员，子模块在 routers/admin/__init__.py 里挂

# ---------- 上传的图片 ----------
# 后台上传的图片保存在 static/uploads/。这个目录在 .gitignore 里，新克隆的仓库里没有，所以启动时先建好；
# exist_ok=True：已经存在就什么都不做
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
# 把 static/ 目录挂到 /static 地址下：浏览器访问 /static/uploads/xxx.jpg，就直接返回这个文件。
# 开发时前端的 vite.config.js 会把 /static 开头的请求转发到这里
app.mount("/static", StaticFiles(directory="static"), name="static")
