from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import Group
from core.security import get_current_admin
from schemas import BaseResponse, GroupCreate, GroupUpdate, GroupRead, GroupWithClasses, GroupResponse


router = APIRouter(prefix="/groups", tags=["Groups"])

@router.get("/with-classes", response_model=GroupResponse)
def get_groups_with_classes(db: Annotated[Session, Depends(get_db)]):
    selection = (select(Group).options(selectinload(Group.item_class)).order_by(Group.id))
    groups = db.scalars(selection).all()
    return {
        "items": groups
    }


@router.get(
    "/ADMIN",
    response_model=BaseResponse[GroupRead],
    dependencies=[Depends(get_current_admin)]
)
def get_groups(db: Annotated[Session, Depends(get_db)]):
    groups = db.scalars(select(Group).order_by(Group.id)).all()
    return {
        "total": len(groups),
        "items": groups
    }


@router.get(
    "/ADMIN/{group_id}",
    response_model=GroupRead,
    dependencies=[Depends(get_current_admin)]
)
def get_group_by_id(group_id: int, db: Annotated[Session, Depends(get_db)]):
    group = db.scalar(select(Group).where(Group.id == group_id))
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Группа с ID '{group_id}' не найдена"
        )
    return group


@router.post(
    "/ADMIN",
    response_model=GroupRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)]
)
def create_group(group_data: GroupCreate, db: Annotated[Session, Depends(get_db)]):
    new_group = Group(**group_data.model_dump())

    db.add(new_group)
    db.commit()
    db.refresh(new_group)
    return new_group


@router.patch(
    "/ADMIN/{group_id}",
    response_model=GroupRead,
    dependencies=[Depends(get_current_admin)]
)
def update_group(
    group_id: int,
    group_data: GroupUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    group = db.scalar(select(Group).where(Group.id == group_id))
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Группа с ID '{group_id}' не найдена"
        )
    update_dict = group_data.model_dump(exclude_unset=True)

    for key, value in update_dict.items():
        setattr(group, key, value)

    db.commit()
    db.refresh(group)
    return group


@router.delete(
    "/ADMIN/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(get_current_admin)]
)
def delete_group(group_id: int, db: Annotated[Session, Depends(get_db)]):
    group = db.scalar(select(Group).where(Group.id == group_id))
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Группа с ID '{group_id}' не найдена"
        )
    try:
        db.delete(group)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Нельзя удалить: запись используется в других таблицах"
        )
    return None
