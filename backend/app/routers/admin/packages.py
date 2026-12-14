
from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import ActiveIn, AdminPackageDetail, AdminPackageItem, PackageIn, ScheduleIn
from app.schemas.catalog import ScheduleOut
from app.services import admin_catalog_service

router = APIRouter(tags=["admin: packages"])



@router.get("/packages", response_model=list[AdminPackageItem])
async def list_packages(db: DB):
    return await admin_catalog_service.list_packages(db)


@router.post("/packages", response_model=AdminPackageDetail, status_code=status.HTTP_201_CREATED)
async def create_package(data: PackageIn, db: DB):
    return await admin_catalog_service.create_package(db, data)


@router.get("/packages/{package_id}", response_model=AdminPackageDetail)
async def get_package(package_id: int, db: DB):
    return await admin_catalog_service.get_admin_package(db, package_id)


@router.put("/packages/{package_id}", response_model=AdminPackageDetail)
async def update_package(package_id: int, data: PackageIn, db: DB):
    return await admin_catalog_service.update_package(db, package_id, data)


@router.patch("/packages/{package_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_package_status(package_id: int, data: ActiveIn, db: DB):
    await admin_catalog_service.set_package_active(db, package_id, data.is_active)



@router.post("/packages/{package_id}/schedules", response_model=ScheduleOut, status_code=status.HTTP_201_CREATED)
async def create_schedule(package_id: int, data: ScheduleIn, db: DB):
    return await admin_catalog_service.create_schedule(db, package_id, data)


@router.put("/schedules/{schedule_id}", response_model=ScheduleOut)
async def update_schedule(schedule_id: int, data: ScheduleIn, db: DB):
    return await admin_catalog_service.update_schedule(db, schedule_id, data)


@router.delete("/schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(schedule_id: int, db: DB):
    await admin_catalog_service.delete_schedule(db, schedule_id)
