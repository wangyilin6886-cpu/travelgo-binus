
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.core.config import settings

MAX_BYTES = 2 * 1024 * 1024


def image_extension(head: bytes) -> str | None:
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    return None


async def save_image(file: UploadFile) -> str:
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The image must be smaller than 2 MB")

    ext = image_extension(content[:12])
    if ext is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Please upload a JPG, PNG or WebP image")

    name = f"{uuid.uuid4().hex}{ext}"
    path = Path(settings.upload_dir) / name

    await run_in_threadpool(path.write_bytes, content)

    return f"/static/uploads/{name}"
