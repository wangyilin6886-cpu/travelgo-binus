
from fastapi import APIRouter, status

from app.core.deps import DB, CurrentUser
from app.schemas.booking import ReviewCreate, ReviewCreated
from app.services import booking_service

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


@router.post("", response_model=ReviewCreated, status_code=status.HTTP_201_CREATED)
async def create_review(data: ReviewCreate, user: CurrentUser, db: DB):
    return await booking_service.create_review(db, user, data)
