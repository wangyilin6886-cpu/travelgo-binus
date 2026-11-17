# =====================================================================
# routers/admin/destinations.py —— 后台：目的地管理（页面 views/admin/Destinations.vue）
#
# 地址前缀 /api/admin/destinations。管理员权限在 routers/admin/__init__.py 的总路由上统一检查，
# 这里的函数不用再写。逻辑在 services/admin_catalog_service.py。
# =====================================================================

from fastapi import APIRouter, status

from app.core.deps import DB
from app.schemas.admin import DestinationIn
from app.schemas.catalog import DestinationOut
from app.services import admin_catalog_service

# tags 决定接口在 /docs 页面上归到哪一组
router = APIRouter(prefix="/destinations", tags=["admin: destinations"])


@router.get("", response_model=list[DestinationOut])
async def list_destinations(db: DB):
    """全部目的地，按编号排。不分页：城市数量不多，前端一次全取。"""
    return await admin_catalog_service.list_destinations(db)


@router.post("", response_model=DestinationOut, status_code=status.HTTP_201_CREATED)
async def create_destination(data: DestinationIn, db: DB):
    """新增目的地，返回 201 和新建的那一行。机场代码已被别的城市占用时 409。"""
    return await admin_catalog_service.create_destination(db, data)


@router.put("/{destination_id}", response_model=DestinationOut)
async def update_destination(destination_id: int, data: DestinationIn, db: DB):
    """修改（整行替换），返回修改后的那一行。不存在 404；机场代码和别的城市重复 409。"""
    return await admin_catalog_service.update_destination(db, destination_id, data)


@router.delete("/{destination_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_destination(destination_id: int, db: DB):
    """删除，成功 204。还有航班、酒店或套餐在用时 409，detail 说明被什么用着。"""
    await admin_catalog_service.delete_destination(db, destination_id)
