from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from app.models import Item, Rarity, Class
from schemas import ItemCreate, ItemUpdate, ItemRead, CatalogResponse

# router = APIRouter(prefix="/items", tags=["Items"])
router = APIRouter(prefix="/catalog")

@router.get("/", response_model=CatalogResponse)
def get_catalog(db: Annotated[Session, Depends(get_db)]):
    items = db.scalars(select(Item).order_by(Item.id)).all()
    return {
        "items": items,
        "count": len(items)
    }

@router.get("/{item_id}/", response_model=ItemRead)
def get_item_by_id(item_id: str, db: Annotated[Session, Depends(get_db)]):
    item = db.scalar(select(Item).where(Item.id == item_id))
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )
    return item

@router.post("/add/", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
def create_item(item_data: ItemCreate, db: Annotated[Session, Depends(get_db)]):
    # Проверяем, существуют ли указанные редкость и класс
    if not db.scalar(select(Rarity).where(Rarity.id == item_data.rarity_id)):
        raise HTTPException(status_code=400, detail=f"Редкость с ID {item_data.rarity_id} не существует")
    
    if not db.scalar(select(Class).where(Class.id == item_data.class_id)):
        raise HTTPException(status_code=400, detail=f"Класс с ID {item_data.class_id} не существует")

    # Превращаем Pydantic схему в словарь и создаем объект модели SQLAlchemy
    new_item = Item(**item_data.model_dump())
    
    db.add(new_item)
    db.commit()
    db.refresh(new_item)  # Обновляем объект, чтобы получить сгенерированный id
    return new_item

@router.patch("/{item_id}/", response_model=ItemRead)
def update_item(
    item_id: str,
    item_data: ItemUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    """Частично обновить существующий предмет."""
    item = db.scalar(select(Item).where(Item.id == item_id))
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )

    # exclude_unset=True берет только те поля, которые реально передал пользователь
    update_dict = item_data.model_dump(exclude_unset=True)

    # Проверяем новые rarity_id и class_id, если их решили поменять
    if "rarity_id" in update_dict:
        if not db.scalar(select(Rarity).where(Rarity.id == update_dict["rarity_id"])):
            raise HTTPException(status_code=400, detail="Указанная редкость не существует")

    if "class_id" in update_dict:
        if not db.scalar(select(Class).where(Class.id == update_dict["class_id"])):
            raise HTTPException(status_code=400, detail="Указанный класс не существует")

    # Обновляем поля объекта
    for key, value in update_dict.items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return item

@router.delete("/{item_id}/", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: str, db: Annotated[Session, Depends(get_db)]):
    """Удалить предмет по ID."""
    item = db.scalar(select(Item).where(Item.id == item_id))
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Предмет с ID '{item_id}' не найден"
        )

    db.delete(item)
    db.commit()
    return None
