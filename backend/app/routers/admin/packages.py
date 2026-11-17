# =====================================================================
# routers/admin/packages.py —— 后台：套餐和出发日期（页面 views/admin/Packages.vue、PackageEdit.vue）
#
# 和酒店一样没有统一前缀：套餐在 /api/admin/packages 下，出发日期的修改、删除在 /api/admin/schedules 下。
# 管理员权限在总路由上统一检查（routers/admin/__init__.py）。逻辑在 services/admin_catalog_service.py。
# =====================================================================

from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import ActiveIn, AdminPackageDetail, AdminPackageItem, PackageIn, ScheduleIn
from app.schemas.catalog import ScheduleOut
from app.services import admin_catalog_service

router = APIRouter(tags=["admin: packages"])


# ---------- 套餐 ----------

@router.get("/packages", response_model=list[AdminPackageItem])
async def list_packages(db: DB):
    """全部套餐（包括停用的），带城市名和出发日期期数。"""
    return await admin_catalog_service.list_packages(db)


@router.post("/packages", response_model=AdminPackageDetail, status_code=status.HTTP_201_CREATED)
async def create_package(data: PackageIn, db: DB):
    """新增套餐，返回 201 和套餐详情（出发日期为空）。前端拿到 package_id 后跳到编辑页加出发日期。"""
    return await admin_catalog_service.create_package(db, data)


@router.get("/packages/{package_id}", response_model=AdminPackageDetail)
async def get_package(package_id: int, db: DB):
    """套餐详情 + 全部出发日期（包括已经出发的）。"""
    return await admin_catalog_service.get_admin_package(db, package_id)


@router.put("/packages/{package_id}", response_model=AdminPackageDetail)
async def update_package(package_id: int, data: PackageIn, db: DB):
    """修改套餐信息，返回修改后的详情。"""
    return await admin_catalog_service.update_package(db, package_id, data)


@router.patch("/packages/{package_id}/status", status_code=status.HTTP_204_NO_CONTENT)
async def set_package_status(package_id: int, data: ActiveIn, db: DB):
    """停用或启用，成功 204。"""
    await admin_catalog_service.set_package_active(db, package_id, data.is_active)


# ---------- 出发日期 ----------

@router.post("/packages/{package_id}/schedules", response_model=ScheduleOut, status_code=status.HTTP_201_CREATED)
async def create_schedule(package_id: int, data: ScheduleIn, db: DB):
    """给套餐加一期出发日期，返回 201 和这一期（剩余名额 = 总名额）。
    出发日期不在今天以后、长度和套餐天数不符 400；同一天已有一期 409。"""
    return await admin_catalog_service.create_schedule(db, package_id, data)


@router.put("/schedules/{schedule_id}", response_model=ScheduleOut)
async def update_schedule(schedule_id: int, data: ScheduleIn, db: DB):
    """修改出发日期。总名额改得比已售还少时 400（CHECK 约束）。"""
    return await admin_catalog_service.update_schedule(db, schedule_id, data)


@router.delete("/schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(schedule_id: int, db: DB):
    """删除出发日期，成功 204。被订过时 409。"""
    await admin_catalog_service.delete_schedule(db, schedule_id)
