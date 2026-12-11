import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine
from app.models import Base
from routers import groups, item_classes, rarities, items, users, profiles, inventory, history, lots, messages, notifications
from services.auction import auction_background_worker
from services.history_service import history_background_worker
from services.notification_service import NotificationService


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    auction_task = asyncio.create_task(auction_background_worker())
    history_task = asyncio.create_task(history_background_worker())
    cleanup_task = asyncio.create_task(NotificationService.periodic_cleanup())
    yield

    for task in (auction_task, history_task):
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

app = FastAPI(
    title="Торговая площадка",
    description="Веб приложение - торговая площадка",
    version="1.0.5",
    lifespan=lifespan
)
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"]
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

app.include_router(groups.router)
app.include_router(item_classes.router)
app.include_router(rarities.router)
app.include_router(items.router)
app.include_router(users.router)
app.include_router(profiles.router)
app.include_router(inventory.router)
app.include_router(history.router)
app.include_router(lots.router)
app.include_router(messages.router)
app.include_router(notifications.router)

FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))

if os.path.exists(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = os.path.abspath(os.path.join(FRONTEND_DIST, full_path))
        if file_path.startswith(FRONTEND_DIST + os.sep) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "insex.html"))

