import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import engine
from app.models import Base
from routers import groups, item_classes, users
from services.auction import auction_background_worker


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    worker_task = asyncio.create_task(auction_background_worker())
    yield

    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Торговая площадка",
    description="Веб приложение - торговая площадка",
    version="1.0.2",
    lifespan=lifespan
)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(groups.router)
app.include_router(item_classes.router)
#app.include_router(rarities.router)
#app.include_router(items.router)
app.include_router(users.router)
# app.include_router(profiles.router)
# app.include_router(inventory.router)
# app.include_router(history.router)
# app.include_router(lot.router)
# app.include_router(messages.router)
# app.include_router(notifications.router)


@app.get("/", tags=["Root"])
def root():
    return {"message": "API работает. Документация доступна по адресу /docs"}
