
from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import AdminAirlineOut, AirlineIn
from app.schemas.catalog import AirlineOut
from app.services import admin_catalog_service

router = APIRouter(prefix="/airlines", tags=["admin: airlines"])


@router.get("", response_model=list[AdminAirlineOut])
async def list_airlines(db: DB):
    return await admin_catalog_service.list_airlines(db)


@router.post("", response_model=AirlineOut, status_code=status.HTTP_201_CREATED)
async def create_airline(data: AirlineIn, db: DB):
    return await admin_catalog_service.create_airline(db, data)


@router.put("/{airline_id}", response_model=AirlineOut)
async def update_airline(airline_id: int, data: AirlineIn, db: DB):
    return await admin_catalog_service.update_airline(db, airline_id, data)


@router.delete("/{airline_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_airline(airline_id: int, db: DB):
    await admin_catalog_service.delete_airline(db, airline_id)
