from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import Rarity
from core.security import get_current_admin
from schemas import BaseResponse, RarityCreate, RarityUpdate, RarityRead, RarityShort


router = APIRouter(prefix="/rarities", tags=["Rarities"])

#Полный список для админа
@router.get(
    "/ADMIN/",
    response_model=BaseResponse[RarityRead],
    dependencies=[Depends(get_current_admin)]
)
def get_rarities(db: Annotated[Session, Depends(get_db)]):
    rarities = db.scalars(select(Rarity).order_by(Rarity.id)).all()
    return {
        "total": len(rarities),
        "items": rarities
    }

#Сокращенный список (без weight) для списка при фильтрации
@router.get("", response_model=BaseResponse[RarityShort])
def get_public_rarities(db: Annotated[Session, Depends(get_db)]):
    rarities = db.scalars(select(Rarity).order_by(Rarity.id)).all()
    return {
        "total": len(rarities),
        "items": rarities
    }


@router.get(
    "/ADMIN/{rarity_id}",
    response_model=RarityRead,
    dependencies=[Depends(get_current_admin)]
)
def get_rarity_by_id(rarity_id: int, db: Annotated[Session, Depends(get_db)]):
    rarity = db.scalar(select(Rarity).where(Rarity.id == rarity_id))
    if not rarity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Редкость с ID '{rarity_id}' не найдена"
        )
    return rarity


@router.post(
    "/ADMIN/",
    response_model=RarityRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)]
)
def create_rarity(rarity_data: RarityCreate, db: Annotated[Session, Depends(get_db)]):
    new_rarity = Rarity(**rarity_data.model_dump())

    db.add(new_rarity)
    db.commit()
    db.refresh(new_rarity)
    return new_rarity


@router.patch(
    "/ADMIN/{rarity_id}",
    response_model=RarityRead,
    dependencies=[Depends(get_current_admin)]
)
def update_rarity(
    rarity_id: int,
    rarity_data: RarityUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    rarity = db.scalar(select(Rarity).where(Rarity.id == rarity_id))
    if not rarity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Редкость с ID '{rarity_id}' не найдена"
        )
    update_dict = rarity_data.model_dump(exclude_unset=True)

    for key, value in update_dict.items():
        setattr(rarity, key, value)

    db.commit()
    db.refresh(rarity)
    return rarity


@router.delete(
    "/ADMIN/{rarity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)]
)
def delete_rarity(rarity_id: int, db: Annotated[Session, Depends(get_db)]):
    rarity = db.scalar(select(Rarity).where(Rarity.id == rarity_id))
    if not rarity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Редкость с ID '{rarity_id}' не найдена"
        )
    try:
        db.delete(rarity)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить: запись используется в других таблицах"
        )
    return None
