
from fastapi import APIRouter, Depends

from app.core.deps import require_admin
from app.routers.admin import (airlines, bookings, destinations, flights, hotels, packages, reports, reviews, uploads,
                               users)

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])

router.include_router(reports.router)
router.include_router(destinations.router)
router.include_router(airlines.router)
router.include_router(flights.router)
router.include_router(hotels.router)
router.include_router(packages.router)
router.include_router(uploads.router)
router.include_router(bookings.router)
router.include_router(users.router)
router.include_router(reviews.router)
