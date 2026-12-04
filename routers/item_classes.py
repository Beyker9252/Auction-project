from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import ItemClass, Group
from core.security import get_current_admin
from schemas import BaseResponse, ItemClassCreate, ItemClassUpdate, ItemClassRead


router = APIRouter(prefix="/item_classes", tags=["Item Classes"])

@router.get(
    "/ADMIN/",
    response_model=BaseResponse[ItemClassRead],
    dependencies=[Depends(get_current_admin)]
)
def get_item_classes(db: Annotated[Session, Depends(get_db)]):
    item_classes = db.scalars(select(ItemClass).order_by(ItemClass.id)).all()
    return {
        "total": len(item_classes),
        "items": item_classes
    }


@router.get(
    "/ADMIN/{item_class_id}",
    response_model=ItemClassRead,
    dependencies=[Depends(get_current_admin)]
)
def get_item_class_by_id(item_class_id: int, db: Annotated[Session, Depends(get_db)]):
    item_class = db.scalar(select(ItemClass).where(ItemClass.id == item_class_id))
    if not item_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Класс предмета с ID '{item_class_id}' не найден"
        )
    return item_class


@router.post(
    "/ADMIN/",
    response_model=ItemClassRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)]
)
def create_item_class(item_class_data: ItemClassCreate, db: Annotated[Session, Depends(get_db)]):
    if item_class_data.group_id is not None:
        group_exists = db.scalar(select(Group.id).where(Group.id == item_class_data.group_id))
        if not group_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Группа с ID '{item_class_data.group_id}' не найдена"
        )
    new_item_class = ItemClass(**item_class_data.model_dump())
    
    db.add(new_item_class)
    db.commit()
    db.refresh(new_item_class)
    return new_item_class


@router.patch(
    "/ADMIN/{item_class_id}",
    response_model=ItemClassRead,
    dependencies=[Depends(get_current_admin)]
)
def update_item_class(
    item_class_id: int,
    item_class_data: ItemClassUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    item_class = db.scalar(select(ItemClass).where(ItemClass.id == item_class_id))
    if not item_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Класс предмета с ID '{item_class_id}' не найден"
        )
    update_dict = item_class_data.model_dump(exclude_unset=True)

    if item_class_data.group_id is not None:
        group_exists = db.scalar(select(Group.id).where(Group.id == item_class_data.group_id))
        if not group_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Группа с ID '{item_class_data.group_id}' не найдена"
            )
    for key, value in update_dict.items():
        setattr(item_class, key, value)

    db.commit()
    db.refresh(item_class)
    return item_class


@router.delete(
    "/ADMIN/{item_class_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)]
)
def delete_item_class(item_class_id: int, db: Annotated[Session, Depends(get_db)]):
    item_class = db.scalar(select(ItemClass).where(ItemClass.id == item_class_id))
    if not item_class:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Класс предмета с ID '{item_class_id}' не найден"
        )
    try:
        db.delete(item_class)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить: запись используется в других таблицах"
        )
    return None
