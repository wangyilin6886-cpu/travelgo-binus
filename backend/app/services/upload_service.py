# =====================================================================
# services/upload_service.py —— 后台上传图片（目的地、酒店、套餐的封面图）
#
# 流程：前端的 el-upload 把文件以 multipart/form-data 发过来（字段名 file）→
#   这里检查大小和格式 → 起一个随机文件名存进 static/uploads/ → 返回访问地址 /static/uploads/xxx.jpg →
#   前端把地址填进表单的 image_url，保存酒店（或套餐、目的地）时一起存进数据库。
# 图片文件本身不进数据库，数据库里只存地址；main.py 把 static/ 目录挂在 /static 下，浏览器直接按地址取文件。
#
# 换图或者表单没保存时，旧文件不会被删除，会留在 uploads 里。课程项目先不处理。
# =====================================================================

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.core.config import settings

MAX_BYTES = 2 * 1024 * 1024  # 2 MB，和前端 ImageUpload.vue 的限制一致


def image_extension(head: bytes) -> str | None:
    """按文件开头的几个字节判断真实格式，返回扩展名；不是 JPG / PNG / WebP 返回 None。

    为什么不看文件名或浏览器报的类型（Content-Type）：这两样都是客户端说了算，
    把 virus.exe 改名成 cat.jpg 就能骗过。每种图片格式的文件开头都有固定的几个字节（叫「魔数」），
    要伪造就得真的是那种格式。
      JPG：FF D8 FF
      PNG：89 50 4E 47 0D 0A 1A 0A（第 2–4 个字节就是字母 PNG）
      WebP：第 0–3 个字节是 RIFF，第 8–11 个字节是 WEBP
    """
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    return None


async def save_image(file: UploadFile) -> str:
    """检查并保存上传的图片，返回它的访问地址。"""
    # 最多读 2 MB + 1 个字节：读到的超过 2 MB 就说明文件太大。
    # 不用 file.read() 全读：有人传 1 GB 的文件，全读进内存服务器就扛不住了
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The image must be smaller than 2 MB")

    ext = image_extension(content[:12])
    if ext is None:  # 空文件、或者不是这三种图片
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please upload a JPG, PNG or WebP image")

    # 文件名用随机的 UUID，不用用户的原文件名：
    #   1. 两个人都传 cover.jpg 不会互相覆盖
    #   2. 原文件名可能带 ../ 之类的路径，拼进路径里就能写到别的目录去
    name = f"{uuid.uuid4().hex}{ext}"
    path = Path(settings.upload_dir) / name  # Path 用 / 拼接路径：static/uploads/xxx.jpg

    # 写文件是「阻塞」操作：写的这段时间整个事件循环都在等，别的请求也卡住。
    # 和 bcrypt 一样放到线程池里执行（见 core/security.py），事件循环继续处理别的请求
    await run_in_threadpool(path.write_bytes, content)

    # 访问地址：main.py 把 static/ 目录挂在 /static 下，所以 static/uploads/xxx.jpg 的地址是 /static/uploads/xxx.jpg
    return f"/static/uploads/{name}"
