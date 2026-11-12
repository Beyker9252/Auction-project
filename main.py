from contextlib import asynccontextmanager
from fastapi import FastAPI

from database import engine
from app.models import Base
from routers import items


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Код при запуске приложения: создаем таблицы, если их еще нет
    Base.metadata.create_all(bind=engine)
    yield
    # Код при остановке приложения (если понадобится закрыть соединения)


app = FastAPI(
    title="Game Auction & Inventory API",
    description="API для управления предметами, инвентарем и торговой площадкой",
    version="1.0.0",
    lifespan=lifespan
)

# Подключаем роутер предметов
app.include_router(items.router)


@app.get("/", tags=["Root"])
def root():
    return {"message": "API работает. Документация доступна по адресу /docs"}
