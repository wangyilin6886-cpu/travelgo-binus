
from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import DestinationIn
from app.schemas.catalog import DestinationOut
from app.services import admin_catalog_service

router = APIRouter(prefix="/destinations", tags=["admin: destinations"])


@router.get("", response_model=list[DestinationOut])
async def list_destinations(db: DB):
    return await admin_catalog_service.list_destinations(db)


@router.post("", response_model=DestinationOut, status_code=status.HTTP_201_CREATED)
async def create_destination(data: DestinationIn, db: DB):
    return await admin_catalog_service.create_destination(db, data)


@router.put("/{destination_id}", response_model=DestinationOut)
async def update_destination(destination_id: int, data: DestinationIn, db: DB):
    return await admin_catalog_service.update_destination(db, destination_id, data)


@router.delete("/{destination_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_destination(destination_id: int, db: DB):
    await admin_catalog_service.delete_destination(db, destination_id)
