# =====================================================================
# routers/admin/uploads.py —— 后台：上传图片（components/ImageUpload.vue 用）
#
# 地址 POST /api/admin/uploads。管理员权限在总路由上统一检查（routers/admin/__init__.py）。
# 逻辑在 services/upload_service.py。
# =====================================================================

from fastapi import APIRouter, UploadFile, status

from app.schemas.admin import UploadOut
from app.services import upload_service

router = APIRouter(prefix="/uploads", tags=["admin: uploads"])


@router.post("", response_model=UploadOut, status_code=status.HTTP_201_CREATED)
async def upload_image(file: UploadFile):
    """上传一张图片（multipart/form-data，字段名 file），返回 {"url": "/static/uploads/<随机名>.jpg"}。
    超过 2 MB、或不是 JPG / PNG / WebP 时 400。

    参数类型写 UploadFile，FastAPI 就从表单里按参数名（file）取出上传的文件，
    不是从 JSON 请求体里取。没传文件时 FastAPI 自动返回 422。
    """
    return {"url": await upload_service.save_image(file)}
