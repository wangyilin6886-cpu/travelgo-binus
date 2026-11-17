# =====================================================================
# routers/admin/ —— 后台接口：地址全部以 /api/admin 开头，全部要求管理员
#
# 后台一共 46 个接口，按后台页面分文件（destinations.py、airlines.py……），
# 这个 __init__.py 把它们合成一个「总路由」，main.py 只要 include 这一个。
#
# 权限检查写在总路由上：dependencies=[Depends(require_admin)]
#   挂在总路由下的每个接口，执行前都会先跑 require_admin：没登录 401，客户 403。
#   开发文档写的是在每个函数参数里写 admin: AdminUser，效果一样，
#   但 46 个函数各写一遍，漏写一个就是一个谁都能调的后台接口；写在这里一个都漏不掉。
#   个别接口需要知道「是哪个管理员」（比如管理员不能停用自己），再在参数里写 admin: AdminUser 取到他。
#   同一个请求里同一个依赖只执行一次（FastAPI 会缓存结果），不会多查一次数据库。
#
# 每写好一个后台模块：在下面 import，再 router.include_router(...) 一行。
# =====================================================================

from fastapi import APIRouter, Depends

from app.core.deps import require_admin
from app.routers.admin import (airlines, bookings, destinations, flights, hotels, packages, reports, reviews, uploads,
                               users)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])

# 子路由的地址接在 /api/admin 后面：destinations.router 的前缀是 /destinations，
# 所以它的 "" 就是 /api/admin/destinations，"/{destination_id}" 就是 /api/admin/destinations/5
router.include_router(reports.router)       # Dashboard 和报表（Dashboard.vue、Reports.vue）
router.include_router(destinations.router)  # 目的地（Destinations.vue）
router.include_router(airlines.router)      # 航空公司（Flights.vue 的第二个标签页）
router.include_router(flights.router)       # 航班（Flights.vue 的第一个标签页）
router.include_router(hotels.router)        # 酒店和房型（Hotels.vue、HotelEdit.vue）
router.include_router(packages.router)      # 套餐和出发日期（Packages.vue、PackageEdit.vue）
router.include_router(uploads.router)       # 上传图片（components/ImageUpload.vue）
router.include_router(bookings.router)      # 订单管理（Bookings.vue、BookingDetail.vue）
router.include_router(users.router)         # 用户管理（Users.vue、UserDetail.vue）
router.include_router(reviews.router)       # 评价管理（Reviews.vue）
