
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import close_pool, get_pool
from app.core.errors import register_error_handlers
from app.routers import admin, auth, bookings, catalog, reviews, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_pool()
    yield
    await close_pool()


app = FastAPI(title="TravelGo API", lifespan=lifespan)

register_error_handlers(app)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(catalog.router)
app.include_router(bookings.router)
app.include_router(reviews.router)
app.include_router(admin.router)

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
