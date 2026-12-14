
from fastapi import APIRouter, UploadFile, status

from app.schemas.admin import UploadOut
from app.services import upload_service

router = APIRouter(prefix="/uploads", tags=["admin: uploads"])


@router.post("", response_model=UploadOut, status_code=status.HTTP_201_CREATED)
async def upload_image(file: UploadFile):
    return {"url": await upload_service.save_image(file)}
