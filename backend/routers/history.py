from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, Path, status, Query
from sqlalchemy import desc, or_, select, delete
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import History, Item, User
from config import ID_PATTERN, ITEM_PRICE_CHART_LIMIT
from core.security import get_current_admin, get_current_user
from schemas import HistorySlot, HistorySlotDetail, ItemDetail


router = APIRouter(prefix="/history", tags=["History"])

@router.get("/me", response_model=List[HistorySlot])
def get_my_history(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    rows = (
        db.scalars(
            select(History)
            .options(
                joinedload(History.item).joinedload(Item.rarity),
                joinedload(History.seller).joinedload(User.profile),
                joinedload(History.buyer).joinedload(User.profile),
            )
            .where(
                or_(
                    History.seller_id == current_user.id,
                    History.buyer_id == current_user.id,
                )
            )
            .order_by(desc(History.date), desc(History.id))
        )
        .unique()
        .all()
    )
    return rows


@router.delete(
    "/ADMIN/all",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def clear_all_history(
    db: Annotated[Session, Depends(get_db)],
    confirm: Annotated[
        bool,
        Query(description="Передайте true для подтверждения полной очистки истории"),
    ] = False,
):
    if not confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Для полной очистки истории передайте параметр confirm=true",
        )

    result = db.execute(delete(History))
    db.commit()

    return {
        "detail": "Вся история транзакций очищена",
        "deleted_records": result.rowcount,
    }


@router.delete(
    "/ADMIN/user/{user_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_admin)],
)
def clear_user_history(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)],
):
    if not db.scalar(select(User.id).where(User.id == user_id)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден",
        )

    result = db.execute(
        delete(History).where(
            or_(
                History.seller_id == user_id,
                History.buyer_id == user_id,
            )
        )
    )
    db.commit()

    return {
        "detail": f"История транзакций пользователя '{user_id}' очищена",
        "deleted_records": result.rowcount,
    }


@router.get(
    "/ADMIN/user/{user_id}",
    response_model=List[HistorySlot],
    dependencies=[Depends(get_current_admin)],
)
def get_user_history(
    user_id: Annotated[str, Path(pattern=ID_PATTERN)],
    db: Annotated[Session, Depends(get_db)],
):
    if not db.scalar(select(User.id).where(User.id == user_id)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Пользователь с ID '{user_id}' не найден",
        )

    rows = (
        db.scalars(
            select(History)
            .options(
                joinedload(History.item).joinedload(Item.rarity),
                joinedload(History.seller).joinedload(User.profile),
                joinedload(History.buyer).joinedload(User.profile),
            )
            .where(
                or_(
                    History.seller_id == user_id,
                    History.buyer_id == user_id,
                )
            )
            .order_by(desc(History.date), desc(History.id))
        )
        .unique()
        .all()
    )
    return rows


@router.get("/{history_id}", response_model=HistorySlotDetail)
def get_history_slot_detail(
    history_id: Annotated[int, Path(ge=1)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    slot = db.scalar(
        select(History)
        .options(
            joinedload(History.item).joinedload(Item.rarity),
            joinedload(History.item).joinedload(Item.item_class),
            joinedload(History.seller).joinedload(User.profile),
            joinedload(History.buyer).joinedload(User.profile),
        )
        .where(History.id == history_id)
    )
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Запись истории с ID '{history_id}' не найдена",
        )

    if current_user.id not in (slot.seller_id, slot.buyer_id) and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="У вас нет доступа к этой записи истории",
        )

    recent_history = db.scalars(
        select(History)
        .where(
            History.item_id == slot.item_id,
            History.seller_id.is_not(None),
            History.buyer_id.is_not(None)
        )
        .order_by(desc(History.date), desc(History.id))
        .limit(ITEM_PRICE_CHART_LIMIT)
    ).all()

    item_detail = ItemDetail(
        name=slot.item.name,
        rarity=slot.item.rarity,
        item_class=slot.item.item_class,
        description=slot.item.description,
        properties=slot.item.properties,
        is_usable=slot.item.is_usable,
        icon=slot.item.icon,
        price_history=list(reversed(recent_history)),
    )

    return HistorySlotDetail(
        id=slot.id,
        item=item_detail,
        seller=slot.seller,
        buyer=slot.buyer,
        date=slot.date,
        amount=slot.amount,
    )
